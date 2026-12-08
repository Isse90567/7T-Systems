from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.features.filtering.models import TokenEvaluation, TokenEvaluationFinding


def save_evaluation(
    db: Session,
    *,
    chain_id: str,
    token_address: str,
    token_symbol: str,
    token_name: str,
    rule_version: str,
    discovery_event_id: str,
    decision: str,
    expires_at: datetime,
    summary: str,
    findings: list[dict[str, Any]],
) -> TokenEvaluation:
    evaluation = TokenEvaluation(
        chain_id=chain_id,
        token_address=token_address,
        token_symbol=token_symbol,
        token_name=token_name,
        rule_version=rule_version,
        discovery_event_id=discovery_event_id,
        decision=decision,
        expires_at=expires_at,
        summary=summary,
    )
    evaluation.findings = [
        TokenEvaluationFinding(
            rule_code=item["rule_code"],
            category=item["category"],
            result=item["result"],
            severity=item["severity"],
            observed_value=item.get("observed_value"),
            expected_value=item.get("expected_value"),
            reason=item.get("reason", ""),
        )
        for item in findings
    ]
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)
    return evaluation


def get_evaluation(db: Session, evaluation_id: str) -> TokenEvaluation | None:
    return db.get(TokenEvaluation, evaluation_id)


def latest_qualified(db: Session, chain_id: str, token_address: str) -> TokenEvaluation | None:
    return db.scalar(
        select(TokenEvaluation)
        .where(
            TokenEvaluation.chain_id == chain_id,
            TokenEvaluation.token_address == token_address,
            TokenEvaluation.decision == "QUALIFIED",
            TokenEvaluation.expires_at > datetime.now(UTC),
        )
        .order_by(TokenEvaluation.evaluated_at.desc())
        .limit(1)
    )


def latest_evaluation(db: Session, chain_id: str, token_address: str) -> TokenEvaluation | None:
    return db.scalar(
        select(TokenEvaluation)
        .where(
            TokenEvaluation.chain_id == chain_id,
            TokenEvaluation.token_address == token_address,
        )
        .order_by(TokenEvaluation.evaluated_at.desc())
        .limit(1)
    )


def evaluated_since(
    db: Session, chain_id: str, token_address: str, since: datetime
) -> bool:
    evaluation = latest_evaluation(db, chain_id, token_address)
    return evaluation is not None and evaluation.evaluated_at >= since


def decision_counts(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(TokenEvaluation.decision, func.count()).group_by(TokenEvaluation.decision)
    ).all()
    return {str(decision): int(count) for decision, count in rows}


def list_evaluations(
    db: Session,
    decision: str | None,
    token: str | None,
    offset: int,
    limit: int,
) -> tuple[list[TokenEvaluation], int]:
    query = select(TokenEvaluation)
    count_query = select(func.count()).select_from(TokenEvaluation)
    if decision:
        query = query.where(TokenEvaluation.decision == decision)
        count_query = count_query.where(TokenEvaluation.decision == decision)
    if token:
        condition = TokenEvaluation.token_symbol.ilike(f"%{token}%") | (
            TokenEvaluation.token_address == token
        )
        query = query.where(condition)
        count_query = count_query.where(condition)
    total = int(db.scalar(count_query) or 0)
    rows = list(
        db.scalars(
            query.order_by(TokenEvaluation.evaluated_at.desc()).offset(offset).limit(limit)
        ).all()
    )
    return rows, total
