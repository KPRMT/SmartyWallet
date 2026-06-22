"""Customer wallet endpoints: wallet list, recharge, balance, spend, transactions."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas.wallet import (
    RechargeRequest,
    RechargeResponse,
    SpendRequest,
    SpendResponse,
    TransactionOut,
    TransactionPage,
    WalletOut,
)
from app.services.wallet_service import WalletService

router = APIRouter(prefix="/wallet", tags=["wallet"])


@router.get("", response_model=list[WalletOut])
def list_wallets(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[WalletOut]:
    wallets = WalletService(db).list_wallets(user.id)
    return [WalletOut.model_validate(w) for w in wallets]


@router.get("/balance", response_model=WalletOut)
def get_balance(
    merchant_group_id: uuid.UUID = Query(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WalletOut:
    wallet = WalletService(db).get_balance(user.id, merchant_group_id)
    return WalletOut.model_validate(wallet)


@router.post("/recharge", response_model=RechargeResponse)
def recharge(
    payload: RechargeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RechargeResponse:
    txn, quote = WalletService(db).recharge(
        user_id=user.id,
        merchant_group_id=payload.merchant_group_id,
        amount_paid=payload.amount_paid,
        store_id=payload.store_id,
        reference=payload.reference,
    )
    return RechargeResponse(
        wallet_id=txn.wallet_id,
        amount_paid=quote.amount_paid,
        bonus_percent=quote.effective_percent,
        bonus_amount=quote.bonus_amount,
        wallet_credit=quote.wallet_credit,
        new_balance=txn.balance_after,
        transaction_id=txn.id,
    )


@router.post("/spend", response_model=SpendResponse)
def spend(
    payload: SpendRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SpendResponse:
    order, txn, quote = WalletService(db).spend(
        user_id=user.id,
        store_id=payload.store_id,
        items=payload.items,
        reference=payload.reference,
    )
    return SpendResponse(
        order_id=order.id,
        transaction_id=txn.id,
        subtotal=quote.subtotal,
        discount_percent=quote.discount_percent,
        discount_amount=quote.discount_amount,
        total_charged=quote.total_charged,
        new_balance=txn.balance_after,
    )


@router.get("/transactions", response_model=TransactionPage)
def transactions(
    merchant_group_id: uuid.UUID = Query(...),
    store_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionPage:
    rows, total = WalletService(db).transactions(
        user_id=user.id,
        merchant_group_id=merchant_group_id,
        store_id=store_id,
        limit=limit,
        offset=offset,
    )
    return TransactionPage(
        items=[TransactionOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
