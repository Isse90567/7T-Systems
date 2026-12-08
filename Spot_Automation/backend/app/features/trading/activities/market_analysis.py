from typing import Any

from temporalio import activity

from app.core.config import get_settings
from app.core.metrics import track_activity
from app.features.market_analysis.service import analyze_snapshot
from app.features.market_data.service import get_snapshot
from app.features.trading.repositories import create_workflow_run, save_analysis
from app.shared.database.session import SessionLocal


def _save_errors(
    session: Any,
    run_id: str,
    symbol: str,
    timeframes: list[str],
    data_status: dict[str, str],
    error: str,
) -> None:
    for timeframe in timeframes:
        save_analysis(
            session,
            run_id,
            symbol,
            timeframe,
            {
                "data_quality_status": data_status.get(timeframe, "UNAVAILABLE"),
                "decision_inputs": {"error": error},
            },
        )


@activity.defn
@track_activity("analyze_market")
async def analyze_market(payload: dict) -> dict:
    settings = get_settings()
    session = SessionLocal()
    try:
        create_workflow_run(session, payload["user_id"], payload["symbol"], payload["run_id"])
        snapshot = get_snapshot(session, payload["symbol"], settings)
        if not snapshot["data_ready"]:
            error = f"Market data is not ready: {snapshot['data_status']}"
            _save_errors(
                session,
                payload["run_id"],
                payload["symbol"],
                list(snapshot["data_status"]),
                snapshot["data_status"],
                error,
            )
            return {
                "symbol": payload["symbol"],
                "data_ready": False,
                "data_status": snapshot["data_status"],
                "error": error,
                "candles_ref": payload.get("candles_ref"),
            }

        result = analyze_snapshot(snapshot, settings)
        for timeframe, summary in result["analysis"].items():
            save_analysis(
                session,
                payload["run_id"],
                payload["symbol"],
                timeframe,
                {**summary, "decision_inputs": result["analysis"]},
            )
        return {
            "symbol": payload["symbol"],
            "data_ready": True,
            "analysis": result["analysis"],
            "data_status": result["data_status"],
            "analysis_version": result["analysis_version"],
            "candles_ref": payload["candles_ref"],
        }
    finally:
        session.close()
