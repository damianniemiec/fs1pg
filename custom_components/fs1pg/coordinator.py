"""Data update coordinator for the FS1PG integration."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
import logging
import socket

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import Fs1pgClient
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
_UPDATE_INTERVAL = timedelta(seconds=30)


@dataclass(frozen=True, slots=True)
class Fs1pgData:
    """State reported by an FS1PG device."""

    is_on: bool
    current_power_w: float
    total_energy_kwh: float


class Fs1pgDataUpdateCoordinator(DataUpdateCoordinator[Fs1pgData]):
    """Fetch one FS1PG status frame for all entities."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        client: Fs1pgClient,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=_UPDATE_INTERVAL,
            always_update=False,
        )
        self._client = client

    async def _async_update_data(self) -> Fs1pgData:
        """Fetch and decode the current device state."""
        try:
            data = await self.hass.async_add_executor_job(self._client.get_status)
            is_on = self._client.get_state(data)
            power_data = self._client.read_power(data)
            if power_data is None:
                raise ValueError(f"Unexpected status frame length: {len(data)}")

            return Fs1pgData(
                is_on=is_on,
                current_power_w=power_data[0],
                total_energy_kwh=power_data[1],
            )
        except (socket.timeout, OSError, IndexError, ValueError) as err:
            raise UpdateFailed(f"Error communicating with {DOMAIN}: {err}") from err

    async def async_turn_on(self) -> None:
        """Turn the plug on and refresh shared state."""
        await self.hass.async_add_executor_job(self._client.turn_on)
        await self.async_request_refresh()

    async def async_turn_off(self) -> None:
        """Turn the plug off and refresh shared state."""
        await self.hass.async_add_executor_job(self._client.turn_off)
        await self.async_request_refresh()
