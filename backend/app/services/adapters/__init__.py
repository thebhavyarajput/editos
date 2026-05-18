"""FrameAI — Adapter Layer Init.

Imports and registers all built-in connectors into the global registry.
Import order matters: FFmpeg must be registered first (it's the fallback).

To add a new connector:
    1. Create your_connector.py implementing BaseConnector
    2. Add the import + registry.register() line here
    3. That's it — the brain, ExecutionEngine, and API all work automatically.
"""
from app.services.adapters.registry import adapter_registry
from app.services.adapters.ffmpeg_connector import ffmpeg_connector
from app.services.adapters.fcpxml_connector import fcpxml_connector
from app.services.adapters.premiere_connector import premiere_connector
from app.services.adapters.davinci_connector import davinci_connector

# Register in priority order — FFmpeg always first (universal fallback)
adapter_registry.register(ffmpeg_connector)
adapter_registry.register(fcpxml_connector)
adapter_registry.register(premiere_connector)
adapter_registry.register(davinci_connector)

__all__ = [
    "adapter_registry",
    "ffmpeg_connector",
    "fcpxml_connector",
    "premiere_connector",
    "davinci_connector",
]
