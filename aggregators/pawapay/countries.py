"""Opérateurs pawaPay pris en charge, par pays (zone franc CFA : XAF et XOF, même
valeur, comptés à l'identique dans la compta MobileWallet). Source : GET /v2/active-conf.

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
}

CURRENCIES = {"XAF", "XOF"}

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
