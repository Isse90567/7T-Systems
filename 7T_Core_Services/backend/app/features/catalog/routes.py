from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.core.errors import ResourceNotFoundError
from app.core.responses import success
from app.features.catalog.models import ProductCatalog
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v1/products", tags=["Products"])


@router.get("")
def list_products(db: Session = Depends(get_db)):
    items = db.query(ProductCatalog).order_by(ProductCatalog.name.asc()).all()
    return success(jsonable_encoder(items))


@router.get("/{product_id}")
def get_product(product_id: str, db: Session = Depends(get_db)):
    item = db.query(ProductCatalog).filter((ProductCatalog.id == product_id) | (ProductCatalog.slug == product_id)).first()
    if not item:
        raise ResourceNotFoundError("Product not found.")
    return success(jsonable_encoder(item))


@router.get("/slug/{slug}")
def get_product_by_slug(slug: str, db: Session = Depends(get_db)):
    item = db.query(ProductCatalog).filter(ProductCatalog.slug == slug).first()
    if not item:
        raise ResourceNotFoundError("Product not found.")
    return success(jsonable_encoder(item))
