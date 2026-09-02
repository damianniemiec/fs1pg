"""Base entity for the FS1PG integration."""
from __future__ import annotations

from homeassistant.helpers.device_registry import (
    CONNECTION_NETWORK_MAC,
    DeviceInfo,
    format_mac,
)
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEFAULT_NAME, DOMAIN, MANUFACTURER
from .coordinator import Fs1pgDataUpdateCoordinator

MODEL = "GWF-S171"


class Fs1pgEntity(CoordinatorEntity):
    """Base entity sharing FS1PG device metadata."""

    def __init__(
        self,
        coordinator: Fs1pgDataUpdateCoordinator,
        device_name: str,
        mac: str,
    ) -> None:
        """Initialize the entity and associate it with its device."""
        super().__init__(coordinator)
        normalized_mac = mac.replace(":", "").replace("-", "")
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, normalized_mac)},
            connections={(CONNECTION_NETWORK_MAC, format_mac(normalized_mac))},
            name=device_name or DEFAULT_NAME,
            manufacturer=MANUFACTURER,
            model=MODEL,
        )
