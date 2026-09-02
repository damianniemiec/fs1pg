"""Platform for sensor integration."""
from __future__ import annotations

import socket, logging
import voluptuous as vol
import homeassistant.helpers.config_validation as cv
from homeassistant.components.sensor import SensorEntity, PLATFORM_SCHEMA
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_FRIENDLY_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import Fs1pgConfigEntry
from .coordinator import Fs1pgDataUpdateCoordinator
from .entity import Fs1pgEntity
from .model import FS1PGSensorEntityDescription

from .const import (
    DOMAIN,
    CONF_MAC_ADDR,
    CONF_IP_ADDR,
    CONF_DEVICE_NAME,
    MANUFACTURER,
    DEFAULT_NAME,
    ATTR_CURRENT_POWER_W,
    ATTR_TODAY_ENERGY_KWH,
    SENSOR_TYPES,
)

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
#     sensors: list[FS1PGCurrentPoweSensor] = []
#     for description in SENSOR_TYPES:
#         sensors.append(
#             FS1PGCurrentPoweSensor(
#                 description, config["device_name"], config["ip"], config["mac"]
#             )
#         )
#     add_devices(sensors)

#     return True


async def async_setup_entry(
    hass: HomeAssistant, entry: Fs1pgConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    name = entry.data[CONF_DEVICE_NAME]
    mac = entry.data[CONF_MAC_ADDR]
    coordinator = entry.runtime_data

    # async_add_entities([FS1PGCurrentPoweSensor(name, ip, mac)])
    sensors: list[FS1PGCurrentPoweSensor] = []
    for description in SENSOR_TYPES:
        sensors.append(FS1PGCurrentPoweSensor(coordinator, description, name, mac))
    async_add_entities(sensors)


class FS1PGCurrentPoweSensor(Fs1pgEntity, SensorEntity):
    """Representation of a Sensor."""

    entity_description: FS1PGSensorEntityDescription
    message_info = "0101030138000000010000005c6c5c6c0000000000000000000000000000000000000000000000000000000000000000xxxxxxxxxxxx0000"

    def __init__(
        self,
        coordinator: Fs1pgDataUpdateCoordinator,
        description: FS1PGSensorEntityDescription,
        deviceName,
        mac,
    ):
        super().__init__(coordinator, deviceName, mac)
        self._attr_name = f"{deviceName} {description.name}"
        self._attr_unique_id = (
            f"{mac.replace(':', '').replace('-', '').lower()}-{description.key}"
        )
        self.entity_description = description

        self.deviceName = deviceName

    @property
    def native_value(self) -> float | None:
        if self.entity_description.key == ATTR_CURRENT_POWER_W:
            return self.coordinator.data.current_power_w
        elif self.entity_description.key == ATTR_TODAY_ENERGY_KWH:
            return self.coordinator.data.total_energy_kwh
