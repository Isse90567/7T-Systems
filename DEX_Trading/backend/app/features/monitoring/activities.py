from temporalio import activity

from app.features.monitoring.services import verify_transaction


@activity.defn
async def verify_transaction_activity(payload: dict) -> dict:
    return await verify_transaction(payload["signature"], payload["execution_id"])
