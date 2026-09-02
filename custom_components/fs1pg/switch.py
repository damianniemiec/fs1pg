from __future__ import annotations

import socket, logging
import voluptuous as vol
import homeassistant.helpers.config_validation as cv
from homeassistant.components.switch import (
    SwitchEntity,
    PLATFORM_SCHEMA,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_FRIENDLY_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.components.switch import SwitchEntityDescription

from . import Fs1pgConfigEntry
from .coordinator import Fs1pgDataUpdateCoordinator
from .const import DOMAIN, CONF_MAC_ADDR, CONF_IP_ADDR, CONF_DEVICE_NAME
from .entity import Fs1pgEntity

_LOGGER = logging.getLogger(__name__)

# PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend(
#     {
#         vol.Required(CONF_MAC_ADDR): cv.string,
#         vol.Required(CONF_IP_ADDR): cv.string,
#         vol.Optional(CONF_DEVICE_NAME, default="fs1pg"): cv.string,
#         vol.Optional(CONF_FRIENDLY_NAME): cv.string,
#     }
# )


# def setup_platform(hass, config, add_devices, discovery_info=None):
#     add_devices([FS1PG(config["device_name"], config["ip"], config["mac"])])

#     return True


async def async_setup_entry(
    hass: HomeAssistant, entry: Fs1pgConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    name = entry.data[CONF_DEVICE_NAME]
    mac = entry.data[CONF_MAC_ADDR]
    coordinator = entry.runtime_data

    async_add_entities([FS1PG(coordinator, deviceName=name, mac=mac)])


class FS1PG(Fs1pgEntity, SwitchEntity):
    entity_description: SwitchEntityDescription
    message_on = "0101010180000000010000005c6c5c6c0000000000000000000000000000000000000000000000000000000000000000xxxxxxxxxxxx0000000000000000000001000000000000000000000001000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    message_off = "0101010180000000010000005c6c5c6c0000000000000000000000000000000000000000000000000000000000000000xxxxxxxxxxxx0000000000000000000001000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    message_info = "0101030138000000010000005c6c5c6c0000000000000000000000000000000000000000000000000000000000000000xxxxxxxxxxxx0000"
    _state = False
    _emeterParams = {}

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

    @property
    def device_state_attributes(self):
        return self._emeterParams

    async def async_turn_on(self, **kwargs) -> None:
        """Turn the plug on."""
        await self.coordinator.async_turn_on()

    async def async_turn_off(self, **kwargs) -> None:
        """Turn the plug off."""
        await self.coordinator.async_turn_off()
