from app.core.config import get_settings


async def get_client():
    from temporalio.client import Client

    settings = get_settings()
    return await Client.connect(settings.temporal_address, namespace=settings.temporal_namespace)
