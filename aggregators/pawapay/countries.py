"""Opérateurs pawaPay pris en charge, par pays. Source : GET /v2/active-conf.
La compta MobileWallet est en XAF : XOF a la même valeur ; les autres devises
(USD pour la RDC, KES, MZN, RWF, SLE, UGX, ZMW) sont converties par `fx.py`.

Réseau canonique MobileWallet : « MTN » et « Orangemoney » pour le Cameroun
(historique), le code pawaPay lui-même pour les autres (ex. « AIRTEL_GAB »).
Clé de réseau en BD (aggregator_fee_rates, app_ledger.balance_network) : « mtn » /
« orange » pour le Cameroun, le code en minuscules sinon (ex. « airtel_gab »).
"""

# code pawaPay -> (pays ISO3, indicatif, devise, libellé)
PROVIDERS: dict[str, tuple[str, str, str, str]] = {
    "MTN_MOMO_CMR": ("CMR", "237", "XAF", "MTN Mobile Money"),
    "ORANGE_CMR": ("CMR", "237", "XAF", "Orange Money"),
    "AIRTEL_GAB": ("GAB", "241", "XAF", "Airtel Money"),
    "MOOV_GAB": ("GAB", "241", "XAF", "Moov Money"),
    "AIRTEL_COG": ("COG", "242", "XAF", "Airtel Money"),
    "MTN_MOMO_COG": ("COG", "242", "XAF", "MTN Mobile Money"),
    "MOOV_BEN": ("BEN", "229", "XOF", "Moov Money"),
    "MTN_MOMO_BEN": ("BEN", "229", "XOF", "MTN Mobile Money"),
    "MOOV_CIV": ("CIV", "225", "XOF", "Moov Money"),
    "MTN_MOMO_CIV": ("CIV", "225", "XOF", "MTN Mobile Money"),
    "ORANGE_CIV": ("CIV", "225", "XOF", "Orange Money"),
    "FREE_SEN": ("SEN", "221", "XOF", "Free Money"),
    "ORANGE_SEN": ("SEN", "221", "XOF", "Orange Money"),
    "AIRTEL_COD": ("COD", "243", "USD", "Airtel Money"),
    "ORANGE_COD": ("COD", "243", "USD", "Orange Money"),
    "VODACOM_MPESA_COD": ("COD", "243", "USD", "M-Pesa"),
    "MPESA_KEN": ("KEN", "254", "KES", "M-Pesa"),
    "VODACOM_MOZ": ("MOZ", "258", "MZN", "M-Pesa"),
    "AIRTEL_RWA": ("RWA", "250", "RWF", "Airtel Money"),
    "MTN_MOMO_RWA": ("RWA", "250", "RWF", "MTN Mobile Money"),
    "ORANGE_SLE": ("SLE", "232", "SLE", "Orange Money"),
    "AIRTEL_OAPI_UGA": ("UGA", "256", "UGX", "Airtel Money"),
    "MTN_MOMO_UGA": ("UGA", "256", "UGX", "MTN Mobile Money"),
    "AIRTEL_OAPI_ZMB": ("ZMB", "260", "ZMW", "Airtel Money"),
    "MTN_MOMO_ZMB": ("ZMB", "260", "ZMW", "MTN Mobile Money"),
    "ZAMTEL_ZMB": ("ZMB", "260", "ZMW", "Zamtel Money"),
}

# Devises au pair du XAF (pas de conversion).
CFA = {"XAF", "XOF"}
CURRENCIES = {cur for _, _, cur, _ in PROVIDERS.values()}
# Pays où le 0 de tête fait partie du numéro (10 chiffres).
KEEP_ZERO = {"CIV", "BEN"}
# Décimales acceptées par pawaPay (0 = montant entier).
DECIMALS = {"USD": 2, "MZN": 2, "SLE": 2, "ZMW": 2}

# Réseaux historiques du Cameroun.
_LEGACY = {"MTN": "MTN_MOMO_CMR", "ORANGEMONEY": "ORANGE_CMR"}
_CANONICAL = {"MTN_MOMO_CMR": "MTN", "ORANGE_CMR": "Orangemoney"}
_KEY = {"MTN_MOMO_CMR": "mtn", "ORANGE_CMR": "orange"}


def provider_of(network: str) -> str | None:
    """Réseau MobileWallet (MTN, Orangemoney ou code pawaPay) -> code pawaPay."""
    n = (network or "").strip().upper()
    if n in PROVIDERS:
        return n
    return _LEGACY.get(n)


def canonical(code: str) -> str:
    """Code pawaPay -> réseau canonique MobileWallet."""
    return _CANONICAL.get(code or "", code or "")


def net_key(code: str) -> str:
    """Code pawaPay -> clé de réseau en BD."""
    return _KEY.get(code or "", (code or "").lower())


def info(network: str) -> tuple[str, str, str, str]:
    """(pays, indicatif, devise, libellé) du réseau ; Cameroun MTN par défaut."""
    return PROVIDERS[provider_of(network) or "MTN_MOMO_CMR"]


def supported() -> list[str]:
    return ["MTN", "Orangemoney", *[c for c in PROVIDERS if c not in _CANONICAL]]


def wallets() -> list[tuple[str, str]]:
    """(pays, devise) de chaque wallet pawaPay utilisé (relevés, soldes)."""
    return sorted({(c, cur) for c, _, cur, _ in PROVIDERS.values()})
