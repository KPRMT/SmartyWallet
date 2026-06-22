"""Admin endpoints: merchant groups, stores, discount rules, wallets, adjustments."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.database import get_db
from app.models import User
from app.schemas.admin import (
    AdminWalletOut,
    DiscountRuleCreate,
    DiscountRuleOut,
    MerchantGroupCreate,
    MerchantGroupOut,
    StoreCreate,
    StoreOut,
    WalletAdjustRequest,
    WalletAdjustResponse,
)
from app.schemas.wallet import TransactionOut
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


# ----------------------------- merchant groups --------------------------- #
@router.post("/merchant-groups", response_model=MerchantGroupOut, status_code=status.HTTP_201_CREATED)
def create_group(payload: MerchantGroupCreate, db: Session = Depends(get_db)) -> MerchantGroupOut:
    group = AdminService(db).create_group(
        name=payload.name, slug=payload.slug, description=payload.description
    )
    return MerchantGroupOut.model_validate(group)


@router.get("/merchant-groups", response_model=list[MerchantGroupOut])
def list_groups(db: Session = Depends(get_db)) -> list[MerchantGroupOut]:
    return [MerchantGroupOut.model_validate(g) for g in AdminService(db).list_groups()]


# ----------------------------------- stores ------------------------------ #
@router.post("/stores", response_model=StoreOut, status_code=status.HTTP_201_CREATED)
def create_store(payload: StoreCreate, db: Session = Depends(get_db)) -> StoreOut:
    store = AdminService(db).create_store(
        merchant_group_id=payload.merchant_group_id,
        name=payload.name,
        code=payload.code,
        is_online=payload.is_online,
    )
    return StoreOut.model_validate(store)


@router.get("/stores", response_model=list[StoreOut])
def list_stores(
    merchant_group_id: uuid.UUID = Query(...), db: Session = Depends(get_db)
) -> list[StoreOut]:
    return [StoreOut.model_validate(s) for s in AdminService(db).list_stores(merchant_group_id)]


# ------------------------------ discount rules --------------------------- #
@router.post("/discount-rules", response_model=DiscountRuleOut, status_code=status.HTTP_201_CREATED)
def create_rule(payload: DiscountRuleCreate, db: Session = Depends(get_db)) -> DiscountRuleOut:
    rule = AdminService(db).create_rule(payload.model_dump())
    return DiscountRuleOut.model_validate(rule)


@router.get("/discount-rules", response_model=list[DiscountRuleOut])
def list_rules(
    merchant_group_id: uuid.UUID | None = Query(default=None),
    store_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[DiscountRuleOut]:
    rules = AdminService(db).list_rules(
        merchant_group_id=merchant_group_id, store_id=store_id
    )
    return [DiscountRuleOut.model_validate(r) for r in rules]


# --------------------------------- wallets ------------------------------- #
@router.get("/wallets", response_model=list[AdminWalletOut])
def list_wallets(
    merchant_group_id: uuid.UUID | None = Query(default=None),
    user_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[AdminWalletOut]:
    wallets = AdminService(db).list_wallets(
        merchant_group_id=merchant_group_id, user_id=user_id
    )
    return [AdminWalletOut.model_validate(w) for w in wallets]


@router.post("/wallet/adjust", response_model=WalletAdjustResponse)
def adjust_wallet(
    payload: WalletAdjustRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> WalletAdjustResponse:
    wallet, txn = AdminService(db).adjust_wallet(
        admin_id=admin.id,
        user_id=payload.user_id,
        merchant_group_id=payload.merchant_group_id,
        amount=payload.amount,
        reason=payload.reason,
    )
    return WalletAdjustResponse(
        wallet_id=wallet.id,
        amount=payload.amount,
        new_balance=wallet.balance,
        transaction_id=txn.id,
    )


# ------------------------------ transactions ----------------------------- #
@router.get("/transactions", response_model=list[TransactionOut])
def list_transactions(
    merchant_group_id: uuid.UUID | None = Query(default=None),
    store_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[TransactionOut]:
    txns = AdminService(db).list_transactions(
        merchant_group_id=merchant_group_id,
        store_id=store_id,
        limit=limit,
        offset=offset,
    )
    return [TransactionOut.model_validate(t) for t in txns]
