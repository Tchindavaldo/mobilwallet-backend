"""Conversion XAF -> devise locale pour les pays hors zone franc CFA.

La compta MobileWallet reste en XAF : seul le montant envoyé à pawaPay est
converti. Taux du jour lu sur open.er-api.com (base XAF), relu toutes les 6 h,
avec une marge de sécurité (défaut 3 %) qui protège du change :
  - dépôt  : local = XAF x taux x (1 + marge), arrondi au-dessus ;
  - retrait : local = XAF x taux / (1 + marge), arrondi en dessous.
Réglages à chaud (table app_settings) :
  - `pawapay_fx_margin` : marge (ex. 0.03) ;
  - `pawapay_fx_override` : JSON {"USD": 610} = XAF pour 1 unité, prioritaire
    sur le taux automatique.
"""

import asyncio
import json
import logging
import math
import time

import httpx

from core.db import db

from . import countries

log = logging.getLogger("ai_browser2")

_URL = "https://open.er-api.com/v6/latest/XAF"
_REFRESH = 6 * 3600
DEFAULT_MARGIN = 0.03

_auto: dict[str, float] = {}   # unités locales pour 1 XAF (source automatique)
_fetched_at = 0.0
_lock = asyncio.Lock()


class FxUnavailable(Exception):
    """Aucun taux connu pour la devise (source injoignable, pas de forçage)."""


async def _fetch() -> None:
    global _auto, _fetched_at
    try:
        async with httpx.AsyncClient(timeout=15) as http:
            r = await http.get(_URL)
            r.raise_for_status()
            rates = r.json().get("rates") or {}
        _auto = {c: float(v) for c, v in rates.items()
                 if c in countries.CURRENCIES and float(v) > 0}
        _fetched_at = time.time()
        log.info("fx: taux relus (%d devises)", len(_auto))
    except (httpx.HTTPError, ValueError) as e:
        log.warning("fx: lecture des taux échouée (%s)", type(e).__name__)


async def ensure() -> None:
    """Relit les taux s'ils ont plus de 6 h (ou jamais lus)."""
    if time.time() - _fetched_at < _REFRESH and _auto:
        return
    async with _lock:
        if time.time() - _fetched_at >= _REFRESH or not _auto:
            await _fetch()


async def _overrides() -> dict[str, float]:
    raw = await db.get_setting("pawapay_fx_override")
    try:
        data = json.loads(raw) if raw else {}
        return {c.upper(): float(v) for c, v in data.items() if float(v) > 0}
    except (ValueError, TypeError, AttributeError):
        return {}


async def margin() -> float:
    raw = await db.get_setting("pawapay_fx_margin")
    try:
        m = float(raw) if raw is not None else DEFAULT_MARGIN
    except ValueError:
        m = DEFAULT_MARGIN
    return min(max(m, 0.0), 0.5)


async def rate(currency: str) -> float:
    """Unités locales pour 1 XAF (sans marge). 1 pour XAF/XOF."""
    cur = (currency or "").upper()
    if cur in countries.CFA:
        return 1.0
    forced = (await _overrides()).get(cur)
    if forced:
        return 1.0 / forced
    await ensure()
    if cur not in _auto:
        raise FxUnavailable(cur)
    return _auto[cur]


def _round(value: float, currency: str, up: bool) -> str:
    dec = countries.DECIMALS.get(currency, 0)
    f = 10 ** dec
    v = (math.ceil(value * f - 1e-9) if up else math.floor(value * f + 1e-9)) / f
    return f"{v:.{dec}f}"


def _deposit(xaf: int, r: float, m: float, currency: str) -> str:
    """Montant débité au client : un seul calcul, pour le paiement ET le prix affiché."""
    return _round(xaf * r * (1 + m), currency, up=True)


async def to_local(xaf: int, currency: str, operation: str) -> str:
    """Montant pawaPay (chaîne) pour `xaf` XAF. operation: deposit | payout."""
    cur = (currency or "").upper()
    if cur in countries.CFA:
        return str(int(xaf))
    r, m = await rate(cur), await margin()
    if operation == "deposit":
        return _deposit(xaf, r, m, cur)
    return _round(xaf * r / (1 + m), cur, up=False)


async def deposit_amounts(amounts: list[int]) -> dict[str, dict[str, str]]:
    """Prix à afficher avant un dépôt : {"3000": {"KES": "657", ...}}, une entrée par
    devise hors zone CFA. Réglages lus une seule fois ; devise sans taux : absente."""
    await ensure()
    over, m = await _overrides(), await margin()
    rates = {c: 1.0 / over[c] if c in over else _auto.get(c)
             for c in sorted(countries.CURRENCIES - countries.CFA)}
    return {str(a): {c: _deposit(a, r, m, c) for c, r in rates.items() if r}
            for a in amounts}


async def to_xaf(amount: float, currency: str) -> float:
    """Montant local -> XAF au taux du jour, sans marge (soldes, relevés)."""
    return float(amount) / await rate(currency)


async def snapshot() -> dict:
    """État pour l'admin : marge, forçages, taux appliqués par devise."""
    await ensure()
    over = await _overrides()
    out = {}
    for cur in sorted(countries.CURRENCIES - countries.CFA):
        try:
            r = await rate(cur)
            out[cur] = {"xaf_per_unit": round(1 / r, 4), "forced": cur in over}
        except FxUnavailable:
            out[cur] = {"xaf_per_unit": None, "forced": False}
    return {"margin": await margin(), "rates": out, "fetched_at": _fetched_at or None,
            "source": _URL}


async def balances_xaf(balances: list[dict]) -> float:
    """Somme des wallets pawaPay en XAF (devises converties au taux du jour, sans
    marge ; devise sans taux connu ou hors pays pris en charge : ignorée)."""
    total = 0.0
    for b in balances:
        cur = (b.get("currency") or "XAF").upper()
        amount = float(b.get("balance") or 0)
        if not amount or cur not in countries.CURRENCIES:
            continue
        try:
            total += await to_xaf(amount, cur)
        except FxUnavailable:
            log.warning("fx: solde %s %s ignoré (pas de taux)", amount, cur)
    return round(total, 2)
