from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.monitoring.models import BlockchainVerification


def get_by_execution(db: Session, execution_id: str) -> BlockchainVerification | None:
    return db.scalar(
        select(BlockchainVerification).where(BlockchainVerification.execution_id == execution_id)
    )


def upsert(db: Session, execution_id: str, values: dict[str, Any]) -> BlockchainVerification:
    record = get_by_execution(db, execution_id)
    if record is None:
        record = BlockchainVerification(execution_id=execution_id, **values)
        db.add(record)
    else:
        for key, value in values.items():
            setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return record
