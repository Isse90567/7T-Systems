from typing import Any

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


def success(data: Any, pagination: dict[str, int] | None = None) -> JSONResponse:
    return JSONResponse(
        content=jsonable_encoder({"success": True, "data": data, "pagination": pagination})
    )


def paginated(items: list[Any], total: int, page: int, limit: int) -> JSONResponse:
    return success(
        items,
        {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": max(1, (total + limit - 1) // limit),
        },
    )
