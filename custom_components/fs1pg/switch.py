from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import Fs1pgConfigEntry
from .coordinator import Fs1pgDataUpdateCoordinator
from .const import CONF_MAC_ADDR, CONF_DEVICE_NAME
from .entity import Fs1pgEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: Fs1pgConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    name = entry.data[CONF_DEVICE_NAME]
    mac = entry.data[CONF_MAC_ADDR]
    coordinator = entry.runtime_data

    async_add_entities([FS1PG(coordinator, deviceName=name, mac=mac)])


class FS1PG(Fs1pgEntity, SwitchEntity):
    def __init__(
        self,
        coordinator: Fs1pgDataUpdateCoordinator,
        deviceName,
        mac,
    ):
        super().__init__(coordinator, deviceName, mac)
        self.deviceName = deviceName
        self.mac = mac.replace(":", "").replace("-", "")

        self._attr_name = f"{deviceName} switch"
        self._attr_unique_id = f"{self.mac}"

    @property
    def name(self):
        return self.deviceName

    @property
    def is_on(self):
        return self.coordinator.data.is_on

    async def async_turn_on(self, **kwargs) -> None:
        """Turn the plug on."""
        await self.coordinator.async_turn_on()

    async def async_turn_off(self, **kwargs) -> None:
        """Turn the plug off."""
        await self.coordinator.async_turn_off()
