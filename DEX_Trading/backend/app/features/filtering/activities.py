from temporalio import activity

from app.features.filtering.services import evaluate_and_store


@activity.defn
async def evaluate_token_activity(payload: dict) -> dict:
    return await evaluate_and_store(payload["token"], payload["discovery_event_id"])
