from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.market_data.models import MarketCandleRecord, PairTimeframeStatus
from app.features.market_data.types import MarketCandle
from app.features.trading.models import TradingPair


def get_pair(db: Session, symbol: str) -> TradingPair | None:
    return db.scalar(select(TradingPair).where(TradingPair.symbol == symbol))


def upsert_candles(
    db: Session, candles: list[MarketCandle]
) -> tuple[int, int, list[str]]:
    inserted = 0
    updated = 0
    conflicts: list[str] = []
    for candle in candles:
        inserted_one, conflict = _upsert_candle(db, candle)
        if inserted_one:
            inserted += 1
        else:
            updated += 1
        if conflict:
            conflicts.append(
                f"{candle.symbol}/{candle.timeframe}/{candle.open_time.isoformat()}"
            )
    db.commit()
    return inserted, updated, conflicts


def upsert_candle(db: Session, candle: MarketCandle) -> tuple[bool, bool]:
    result = _upsert_candle(db, candle)
    db.commit()
    return result


def _upsert_candle(db: Session, candle: MarketCandle) -> tuple[bool, bool]:
    pair = get_pair(db, candle.symbol)
    if pair is None:
        raise ValueError(f"Unsupported trading pair: {candle.symbol}")
    record = db.scalar(
        select(MarketCandleRecord).where(
            MarketCandleRecord.trading_pair_id == pair.id,
            MarketCandleRecord.timeframe == candle.timeframe,
            MarketCandleRecord.open_time == candle.open_time,
        )
    )
    values = {
        "close_time": candle.close_time,
        "open": Decimal(str(candle.open)),
        "high": Decimal(str(candle.high)),
        "low": Decimal(str(candle.low)),
        "close": Decimal(str(candle.close)),
        "volume": Decimal(str(candle.volume)),
        "provider": candle.provider,
        "provider_market_id": candle.provider_market_id,
        "retrieved_at": candle.retrieved_at,
        "is_closed": candle.is_closed,
        "validation_status": candle.validation_status,
    }
    if record is None:
        db.add(
            MarketCandleRecord(
                id=str(uuid4()),
                trading_pair_id=pair.id,
                timeframe=candle.timeframe,
                open_time=candle.open_time,
                **values,
            )
        )
        return True, False
    conflict = any(
        getattr(record, field) != value
        for field, value in values.items()
        if field not in {"provider", "retrieved_at", "is_closed", "validation_status"}
    )
    for field, value in values.items():
        setattr(record, field, value)
    return False, conflict


def save_status(
    db: Session,
    symbol: str,
    timeframe: str,
    status: str,
    latest_candle: MarketCandle | None = None,
    candle_count: int = 0,
    error: str | None = None,
) -> None:
    pair = get_pair(db, symbol)
    if pair is None:
        return
    record = db.scalar(
        select(PairTimeframeStatus).where(
            PairTimeframeStatus.trading_pair_id == pair.id,
            PairTimeframeStatus.timeframe == timeframe,
        )
    )
    if record is None:
        record = PairTimeframeStatus(
            id=str(uuid4()),
            trading_pair_id=pair.id,
            timeframe=timeframe,
        )
        db.add(record)
    record.status = status
    record.latest_open_time = latest_candle.open_time if latest_candle else None
    record.latest_close_time = latest_candle.close_time if latest_candle else None
    record.candle_count = candle_count
    record.last_error = error[:1000] if error else None
    record.last_sync_at = datetime.now(UTC)
    db.commit()


def get_latest_open_time(db: Session, symbol: str, timeframe: str) -> datetime | None:
    pair = get_pair(db, symbol)
    if pair is None:
        return None
    return db.scalar(
        select(MarketCandleRecord.open_time)
        .where(
            MarketCandleRecord.trading_pair_id == pair.id,
            MarketCandleRecord.timeframe == timeframe,
            MarketCandleRecord.validation_status == "VALID",
        )
        .order_by(MarketCandleRecord.open_time.desc())
        .limit(1)
    )


def get_status(db: Session, symbol: str, timeframe: str) -> str:
    pair = get_pair(db, symbol)
    if pair is None:
        return "UNAVAILABLE"
    record = db.scalar(
        select(PairTimeframeStatus).where(
            PairTimeframeStatus.trading_pair_id == pair.id,
            PairTimeframeStatus.timeframe == timeframe,
        )
    )
    return record.status if record else "INITIALIZING"


def get_candles(db: Session, symbol: str, timeframe: str, limit: int) -> list[MarketCandle]:
    pair = get_pair(db, symbol)
    if pair is None:
        return []
    rows = db.scalars(
        select(MarketCandleRecord)
        .where(
            MarketCandleRecord.trading_pair_id == pair.id,
            MarketCandleRecord.timeframe == timeframe,
            MarketCandleRecord.is_closed.is_(True),
            MarketCandleRecord.validation_status == "VALID",
        )
        .order_by(MarketCandleRecord.open_time.desc())
        .limit(limit)
    ).all()
    rows = list(reversed(rows))
    return [
        MarketCandle(
            symbol=symbol,
            timeframe=row.timeframe,
            open_time=row.open_time,
            close_time=row.close_time,
            open=float(row.open),
            high=float(row.high),
            low=float(row.low),
            close=float(row.close),
            volume=float(row.volume),
            provider=row.provider,
            provider_market_id=row.provider_market_id,
            retrieved_at=row.retrieved_at,
            is_closed=bool(row.is_closed),
            validation_status=row.validation_status,
        )
        for row in rows
    ]
