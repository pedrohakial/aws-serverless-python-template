"""
Item CRUD endpoints — includes S3 presigned URL generation.
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.item import Item
from app.db.models.user import User
from app.db.session import get_db
from app.services.auth_service import get_current_active_user
from app.services.s3_service import S3Service

router = APIRouter()


class ItemCreate(BaseModel):
    title: str
    description: Optional[str] = None


class ItemRead(BaseModel):
    id: str
    title: str
    description: Optional[str]
    owner_id: str
    s3_key: Optional[str]

    model_config = {"from_attributes": True}


class PresignedUpload(BaseModel):
    upload_url: str
    s3_key: str


@router.post("/", response_model=ItemRead, status_code=status.HTTP_201_CREATED)
async def create_item(
    payload: ItemCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> ItemRead:
    item = Item(**payload.model_dump(), owner_id=current_user.id)
    db.add(item)
    await db.flush()
    return ItemRead.model_validate(item)


@router.get("/", response_model=List[ItemRead])
async def list_items(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> List[ItemRead]:
    result = await db.execute(
        select(Item).where(Item.owner_id == current_user.id).offset(skip).limit(limit)
    )
    return [ItemRead.model_validate(i) for i in result.scalars().all()]


@router.get("/{item_id}", response_model=ItemRead)
async def get_item(
    item_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> ItemRead:
    result = await db.execute(select(Item).where(Item.id == item_id))
    item = result.scalar_one_or_none()
    if not item or item.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    return ItemRead.model_validate(item)


@router.post("/{item_id}/upload-url", response_model=PresignedUpload)
async def get_upload_url(
    item_id: str,
    content_type: str = "application/octet-stream",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> PresignedUpload:
    """Generate a presigned S3 URL for direct browser-to-S3 uploads."""
    result = await db.execute(select(Item).where(Item.id == item_id))
    item = result.scalar_one_or_none()
    if not item or item.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")

    s3 = S3Service()
    s3_key = f"items/{current_user.id}/{item_id}"
    url = s3.generate_presigned_upload(s3_key, content_type=content_type)

    item.s3_key = s3_key
    return PresignedUpload(upload_url=url, s3_key=s3_key)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(
    item_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> None:
    result = await db.execute(select(Item).where(Item.id == item_id))
    item = result.scalar_one_or_none()
    if not item or item.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    await db.delete(item)
