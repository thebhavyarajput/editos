"""FrameAI — Connector status API router."""
import logging
from fastapi import APIRouter
from app.services.adapters.registry import adapter_registry

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/connectors", tags=["connectors"])


@router.get("")
async def list_connectors():
    """List all registered connectors and their current availability."""
    statuses = adapter_registry.list_all()
    return {
        "connectors": [s.to_dict() for s in statuses],
        "default": adapter_registry.default.name,
        "count": len(statuses),
    }


@router.get("/{name}/status")
async def connector_status(name: str):
    """Check the availability status of a specific connector."""
    connector = adapter_registry.get(name)
    if not connector:
        from fastapi import HTTPException
        raise HTTPException(404, f"Connector '{name}' not registered")
    return connector.get_status().to_dict()
