"""FrameAI — Connector Registry.

Plugin registry that manages all NLE connectors.
Connectors self-register at import time.
The ExecutionEngine uses this to route edit plans to the right connector.
"""
import logging
from app.services.adapters.base_connector import BaseConnector, ConnectorStatus, ConnectorAvailability

logger = logging.getLogger(__name__)


class ConnectorRegistry:
    """
    Central registry of all available NLE connectors.

    Usage:
        registry.register(FFmpegConnector())
        registry.register(FCPXMLConnector())

        connector = registry.get("fcpxml")
        available  = registry.list_available()
    """

    def __init__(self):
        self._connectors: dict[str, BaseConnector] = {}
        self._status_cache: dict[str, ConnectorStatus] = {}

    def register(self, connector: BaseConnector) -> None:
        """Register a connector. Called at startup."""
        self._connectors[connector.name] = connector
        logger.info(f"[Registry] Registered connector: {connector.display_name} ({connector.name})")

    def get(self, name: str) -> BaseConnector | None:
        """Get a connector by name. Returns None if not found."""
        return self._connectors.get(name)

    def get_or_fallback(self, name: str) -> BaseConnector:
        """
        Get a connector by name.
        Falls back to FFmpeg if not found or unavailable.
        Always returns a connector.
        """
        connector = self._connectors.get(name)
        if connector is None:
            logger.warning(f"[Registry] Connector '{name}' not found, using FFmpeg fallback")
            return self._connectors["ffmpeg"]

        status = connector.get_status()
        if status.availability != ConnectorAvailability.AVAILABLE:
            logger.warning(
                f"[Registry] Connector '{name}' unavailable ({status.message}), "
                f"using FFmpeg fallback"
            )
            return self._connectors["ffmpeg"]

        return connector

    def list_all(self) -> list[ConnectorStatus]:
        """List all registered connectors with their current status."""
        statuses = []
        for connector in self._connectors.values():
            status = connector.get_status()
            self._status_cache[connector.name] = status
            statuses.append(status)
        return statuses

    def list_available(self) -> list[ConnectorStatus]:
        """List only available connectors."""
        return [s for s in self.list_all()
                if s.availability == ConnectorAvailability.AVAILABLE]

    def probe_all(self) -> None:
        """Probe all connectors and log their availability. Called at startup."""
        logger.info("[Registry] Probing all connectors...")
        for connector in self._connectors.values():
            status = connector.get_status()
            self._status_cache[connector.name] = status
            symbol = "✓" if status.availability == ConnectorAvailability.AVAILABLE else "✗"
            logger.info(
                f"[Registry]   {symbol} {connector.display_name}: "
                f"{status.availability.value} — {status.message}"
            )

    @property
    def default(self) -> BaseConnector:
        """Always returns the FFmpeg connector (universal fallback)."""
        return self._connectors["ffmpeg"]

    def __len__(self) -> int:
        return len(self._connectors)

    def __contains__(self, name: str) -> bool:
        return name in self._connectors


# Global singleton — imported everywhere
adapter_registry = ConnectorRegistry()
