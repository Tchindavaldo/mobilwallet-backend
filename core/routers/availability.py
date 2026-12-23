"""Route disponibilité : état temps réel des opérateurs (MTN, Orange…) chez un
agrégateur, montant minimum d'un dépôt et prix en devise locale, pour savoir AVANT
un /pay ou /payout si l'opération passera et ce que le client paiera."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field

from core import aggregator_ops, availability, deposit_limits, registry
from core.schemas.operations import PredictNetworkRequest
from core.auth import AuthContext, require_api_key

router = APIRouter()


@router.get(
    "/availability",
    tags=["availability"],
    summary="Disponibilité des opérateurs",
    responses={404: {"description": "Agrégateur inconnu."},
               502: {"description": "Agrégateur injoignable, réessayez."}},
)
async def operators_availability(aggregator: str = Query("pawapay"),
                                 ctx: AuthContext = Depends(require_api_key)):
    """Statut par opérateur et par opération (deposit, payout, refund) :
    OPERATIONAL (normal), DELAYED (payouts/refunds mis en file : acceptés,
    exécutés plus tard), CLOSED (refusé : utilisez l'autre réseau).
    Liste vide si l'agrégateur ne publie pas cette information."""
    if aggregator not in registry.names():
        raise HTTPException(404, {"error": "unknown_aggregator",
                                  "supported_aggregators": registry.names()})
    rows = await availability.list_availability(aggregator)
    if rows is None:
        raise HTTPException(502, "Agrégateur injoignable, réessayez.")
    return {"aggregator": aggregator, "operators": rows}


@router.get(
    "/availability/status-page",
    tags=["availability"],
    summary="Page de statut de l'agrégateur",
    responses={404: {"description": "Agrégateur inconnu."},
               502: {"description": "Page de statut injoignable, réessayez."}},
)
async def operators_status_page(aggregator: str = Query("pawapay"),
                                ctx: AuthContext = Depends(require_api_key)):
    """Ce que l'agrégateur publie sur sa page de statut publique, pour votre
    pays : état de chaque réseau et opération (`operational`,
    `degraded_performance`, `partial_outage`, `major_outage`) et incidents non
    résolus avec leur dernier message. Informatif : ne bloque aucun paiement
    (seul `/availability` fait foi). Vide si l'agrégateur n'a pas de page de statut."""
    if aggregator not in registry.names():
        raise HTTPException(404, {"error": "unknown_aggregator",
                                  "supported_aggregators": registry.names()})
    page = await availability.status_page(aggregator)
    if page is None:
        raise HTTPException(502, "Page de statut injoignable, réessayez.")
    return {"aggregator": aggregator, **page}


@router.get(
    "/pay/minimum",
    tags=["availability"],
    summary="Montant minimum (et maximum) d'un dépôt",
    responses={404: {"description": "Agrégateur inconnu."}},
)
async def deposit_minimum(aggregator: str = Query("pawapay"),
                          network: str | None = Query(None, description="MTN | Orange ; vide = page de paiement"),
                          ctx: AuthContext = Depends(require_api_key)):
    """`min` : en dessous, /pay et /pay/page refusent (422 amount_too_low).
    C'est le plus grand entre le minimum de l'agrégateur et le nôtre (montant qui
    laisse au moins 1 F à votre app après frais, commission et réserve de
    payout, tous arrondis au franc supérieur). Recalculé selon la config."""
    if aggregator not in registry.names():
        raise HTTPException(404, {"error": "unknown_aggregator",
                                  "supported_aggregators": registry.names()})
    return {"aggregator": aggregator,
            **await deposit_limits.limits(aggregator, network, ctx.app_id)}


@router.get(
    "/pay/local-amounts",
    tags=["availability"],
    summary="Prix d'un dépôt dans la devise locale du payeur",
    responses={400: {"description": "Agrégateur sans conversion de devise."},
               404: {"description": "Agrégateur inconnu."}},
)
async def deposit_local_amounts(
    amount: list[Annotated[int, Field(gt=0)]] = Query(
        ..., min_length=1, max_length=50, description="Montant en XAF, répétable (50 au plus)."),
    aggregator: str = Query("pawapay"),
    ctx: AuthContext = Depends(require_api_key),
):
    """Ce qui sera débité au client pour chaque montant XAF, dans chaque devise hors
    zone franc CFA : même calcul que /pay (taux du jour + marge), à afficher comme prix
    avant le paiement. XAF et XOF sont absents (montant inchangé), comme une devise
    sans taux connu."""
    if aggregator not in registry.names():
        raise HTTPException(404, {"error": "unknown_aggregator",
                                  "supported_aggregators": registry.names()})
    return {"aggregator": aggregator,
            "amounts": await aggregator_ops.call(aggregator, "deposit_amounts", amount)}


@router.post(
    "/operators/predict",
    tags=["availability"],
    summary="Deviner l'opérateur d'un numéro",
    responses={400: {"description": "Agrégateur sans prédiction d'opérateur."}},
)
async def predict_network(req: PredictNetworkRequest,
                          ctx: AuthContext = Depends(require_api_key)):
    """À partir d'un numéro saisi librement (espaces, +237, 0…), renvoie le
    numéro au format international et son opérateur (`network` utilisable
    tel quel dans /pay)."""
    return await aggregator_ops.call(req.aggregator, "predict_network", req.phone)
