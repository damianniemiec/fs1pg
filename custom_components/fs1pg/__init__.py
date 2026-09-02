"""FS1PG integration."""
from __future__ import annotations

import logging

from homeassistant.const import Platform
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .client import Fs1pgClient
from .const import CONF_IP_ADDR, CONF_MAC_ADDR, SENSOR_TYPES
from .coordinator import Fs1pgDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

Fs1pgConfigEntry = ConfigEntry[Fs1pgDataUpdateCoordinator]
PLATFORMS = [Platform.SWITCH, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: Fs1pgConfigEntry) -> bool:
    """Set up FS1PG from a config entry."""
    client = Fs1pgClient(
        entry.data[CONF_IP_ADDR],
        entry.data[CONF_MAC_ADDR],
    )
    coordinator = Fs1pgDataUpdateCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: Fs1pgConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    return unload_ok


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate sensor unique IDs from the device name to the device MAC."""
    if entry.version != 1:
        return False

    if entry.minor_version < 2:
        mac = entry.data[CONF_MAC_ADDR].replace(":", "").replace("-", "").lower()
        entity_registry = er.async_get(hass)
        sensor_entries = er.async_entries_for_config_entry(entity_registry, entry.entry_id)

        for description in SENSOR_TYPES:
            new_unique_id = f"{mac}-{description.key}"
            existing_entity_id = entity_registry.async_get_entity_id(
                Platform.SENSOR,
                entry.domain,
                new_unique_id,
            )

            for entity_entry in sensor_entries:
                if entity_entry.domain != Platform.SENSOR:
                    continue
                if entity_entry.unique_id == new_unique_id:
                    continue
                if not entity_entry.unique_id.endswith(f"-{description.key}"):
                    continue
                if existing_entity_id and existing_entity_id != entity_entry.entity_id:
                    _LOGGER.warning(
                        "Cannot migrate %s to duplicate unique ID %s",
                        entity_entry.entity_id,
                        new_unique_id,
                    )
                    continue

                _LOGGER.debug(
                    "Migrating %s unique ID from %s to %s",
                    entity_entry.entity_id,
                    entity_entry.unique_id,
                    new_unique_id,
                )
                entity_registry.async_update_entity(
                    entity_entry.entity_id,
                    new_unique_id=new_unique_id,
                )

        hass.config_entries.async_update_entry(entry, minor_version=2)

    return True
