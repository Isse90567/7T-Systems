import uuid
from sqlalchemy.orm import Session
from app.features.catalog.models import ProductCatalog

DEFAULT_PRODUCTS = [
    {
        "slug": "spot-automation",
        "name": "Spot Automation",
        "description": "Automated Binance spot trading with managed risk controls.",
        "logo_url": None,
        "status": "ACTIVE",
        "plans": [
            {"plan_id": "spot-monthly", "name": "Monthly", "currency": "USDT", "monthly_price": "29", "duration_days": 30, "is_active": True, "installments": [{"installment_number": 1, "amount": "29", "duration_days": 30}]}
        ],
        "metadata": {"product_key": "spot-automation"},
    },
    {
        "slug": "dex-trading",
        "name": "DEX Trading",
        "description": "Solana DEX trading automation for discovered opportunities.",
        "logo_url": None,
        "status": "ACTIVE",
        "plans": [
            {"plan_id": "dex-monthly", "name": "Monthly", "currency": "USDT", "monthly_price": "29", "duration_days": 30, "is_active": True, "installments": [{"installment_number": 1, "amount": "29", "duration_days": 30}]}
        ],
        "metadata": {"product_key": "dex-trading"},
    },
]


def seed_products(db: Session) -> None:
    for item in DEFAULT_PRODUCTS:
        existing = db.query(ProductCatalog).filter(ProductCatalog.slug == item["slug"]).first()
        if existing:
            # keep existing id/slug; fill missing core fields only
            if not existing.plans:
                existing.plans = item["plans"]
            if not existing.name:
                existing.name = item["name"]
            continue
        db.add(ProductCatalog(id=str(uuid.uuid4()), **item))
    db.commit()
