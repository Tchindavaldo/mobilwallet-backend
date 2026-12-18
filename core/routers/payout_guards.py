"""Contrôles d'un payout AVANT tout débit (utilisés par core/routers/payout.py et
payout_ops.py) : agrégateur et réseau stricts, solde opérateur à débiter
(`source_network`), anti-doublon par bénéficiaire.
"""

from fastapi import HTTPException

from core import registry
from core.db import db
from core.schemas.payout import PayoutRequest

# Codes accountBankCode acceptés AU PAYOUT — STRICT, aucune conversion ni variante.
# Le client doit envoyer EXACTEMENT l'une de ces valeurs (DigiKUNTZ les exige telles
# quelles). Différent du payin (qui tolère 'orange' -> 'Orangemoney').
_PAYOUT_BANK_CODES = ("ORANGEMONEY", "MTN")


def _payout_codes(aggregator: str) -> tuple[str, ...]:
    """Codes stricts acceptés pour cet agrégateur : ORANGEMONEY | MTN, plus les
    codes opérateur complets qu'il déclare (ex. 'AIRTEL_GAB'), en MAJUSCULES."""
    cls = registry.get(aggregator)
    extra = [n.upper() for n in (getattr(cls, "supported_networks", None) or []) if "_" in n]
    return _PAYOUT_BANK_CODES + tuple(extra)

# Agrégateurs supportant le payout -> module exposant initiate_payout /
# poll_payout_status / friendly_msg / PayoutUpstreamError (même interface).
_PAYOUT_FLOWS = {
    "digikuntz": "aggregators.digikuntz.payout_flow",
    "pawapay": "aggregators.pawapay.payout_flow",
}


def _validate_payout_aggregator_and_network(req: PayoutRequest) -> None:
    """Valide l'agrégateur et exige un account_bank_code STRICT (ORANGEMONEY|MTN),
    sans aucune tolérance/conversion. Lève 404/400/422 sinon."""
    if req.aggregator not in registry.names():
        raise HTTPException(
            404,
            {"error": "unknown_aggregator",
             "message": f"Agrégateur '{req.aggregator}' inconnu.",
             "supported_aggregators": registry.names()},
        )
    if req.aggregator not in _PAYOUT_FLOWS:
        raise HTTPException(
            400,
            {"error": "payout_unsupported",
             "message": f"L'agrégateur '{req.aggregator}' ne supporte pas les payouts."},
        )
    codes = _payout_codes(req.aggregator)
    if req.account_bank_code not in codes:
        raise HTTPException(
            422,
            {"error": "invalid_network",
             "message": f"account_bank_code doit être exactement l'un de "
                        f"{list(codes)} (reçu : '{req.account_bank_code}').",
             "aggregator": req.aggregator,
             "supported_account_bank_codes": list(codes)},
        )


async def _require_source_network(req: PayoutRequest, app_id: int) -> None:
    """Exige le solde opérateur à débiter (`source_network`, même liste stricte
    que account_bank_code). Absent ou invalide : 422 SANS solde (le solde n'est
    renvoyé que sur solde insuffisant), rien n'est débité."""
    codes = _payout_codes(req.aggregator)
    if req.source_network in codes:
        return
    if req.source_network:
        error = "source_network_invalid"
        message = (f"source_network invalide : '{req.source_network}'. Valeurs acceptées, "
                   "exactement en MAJUSCULES : 'MTN', 'ORANGEMONEY' ou un code opérateur "
                   "complet (ex. 'AIRTEL_GAB').")
    else:
        error = "source_network_required"
        message = ("Choisissez le solde opérateur à débiter : source_network = 'MTN' ou "
                   "'ORANGEMONEY' (en MAJUSCULES).")
    raise HTTPException(
        422,
        {"error": error,
         "message": message,
         "aggregator": req.aggregator,
         "supported_source_networks": list(codes)},
    )


async def _guard_duplicate_payout(req: PayoutRequest) -> None:
    """Garde anti-doublon : au plus un payout 'pending' par bénéficiaire."""
    last = await db.last_payout_for_account(req.aggregator, req.account_number)
    if not last:
        return
    if (last.get("status") or "").lower() == "pending":
        raise HTTPException(
            409,
            {
                "error": "pending_exists",
                "message": (
                    f"Un virement est déjà en cours (pending) vers le compte "
                    f"{req.account_number}. Veuillez attendre son aboutissement."
                ),
                "aggregator": req.aggregator,
                "account_number": req.account_number,
                "transaction_id": last.get("id"),
            },
        )
