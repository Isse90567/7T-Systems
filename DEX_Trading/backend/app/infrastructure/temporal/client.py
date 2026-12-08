from typing import Any

from temporalio.client import Client, TLSConfig

from app.core.config import get_settings

_client: Client | None = None


async def get_client() -> Client:
    global _client
    if _client is None:
        settings = get_settings()
        tls = TLSConfig() if (settings.temporal_tls or settings.temporal_api_key) else None
        kwargs: dict[str, Any] = {"namespace": settings.temporal_namespace, "tls": tls}
        if settings.temporal_api_key:
            kwargs["api_key"] = settings.temporal_api_key
        _client = await Client.connect(settings.temporal_address, **kwargs)
    return _client


async def start_workflow(workflow: str, arg: Any, workflow_id: str) -> str:
    settings = get_settings()
    client = await get_client()
    handle = await client.start_workflow(
        workflow,
        arg,
        id=workflow_id,
        task_queue=settings.temporal_task_queue,
    )
    return handle.id
