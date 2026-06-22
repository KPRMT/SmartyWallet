"""Public catalog reads for authenticated customers (groups, stores, items)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.errors import NotFoundError
from app.models import User
from app.repositories.catalog_repo import (
    MerchantGroupRepository,
    StoreItemRepository,
    StoreRepository,
)
from app.schemas.admin import MerchantGroupOut, StoreOut
from app.schemas.common import ORMModel

router = APIRouter(prefix="/catalog", tags=["catalog"])


class StoreItemOut(ORMModel):
    id: uuid.UUID
    store_id: uuid.UUID
    sku: str
    name: str
    price: float


@router.get("/merchant-groups", response_model=list[MerchantGroupOut])
def list_groups(
    _: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[MerchantGroupOut]:
    return [MerchantGroupOut.model_validate(g) for g in MerchantGroupRepository(db).list()]


@router.get("/stores", response_model=list[StoreOut])
def list_stores(
    merchant_group_id: uuid.UUID = Query(...),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[StoreOut]:
    return [StoreOut.model_validate(s) for s in StoreRepository(db).list_by_group(merchant_group_id)]


@router.get("/stores/{store_id}/items", response_model=list[StoreItemOut])
def list_items(
    store_id: uuid.UUID,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[StoreItemOut]:
    store = StoreRepository(db).get(store_id)
    if not store:
        raise NotFoundError("Store not found", code="STORE_NOT_FOUND")
    return [StoreItemOut.model_validate(i) for i in StoreItemRepository(db).list_by_store(store_id)]
