from __future__ import annotations

from typing import Any
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.device_registry import format_mac

from .const import CONF_MAC_ADDR, CONF_IP_ADDR, CONF_DEVICE_NAME, DOMAIN


class Fs1pgConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the FS1PG config flow."""

    MINOR_VERSION = 2

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial setup step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                mac = format_mac(user_input[CONF_MAC_ADDR])
            except ValueError:
                errors[CONF_MAC_ADDR] = "invalid_mac"
            else:
                await self.async_set_unique_id(mac, raise_on_progress=False)
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=user_input[CONF_DEVICE_NAME],
                    data={**user_input, CONF_MAC_ADDR: mac},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_MAC_ADDR): str,
                    vol.Required(CONF_IP_ADDR): str,
                    vol.Required(CONF_DEVICE_NAME): str,
                }
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Allow the IP address and display name to be updated."""
        entry = self._get_reconfigure_entry()

        if user_input is not None:
            await self.async_set_unique_id(
                entry.unique_id or entry.data[CONF_MAC_ADDR]
            )
            self._abort_if_unique_id_mismatch()

            self.hass.config_entries.async_update_entry(
                entry,
                title=user_input[CONF_DEVICE_NAME],
            )
            return self.async_update_reload_and_abort(
                entry,
                data_updates=user_input,
            )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_IP_ADDR,
                        default=entry.data[CONF_IP_ADDR],
                    ): str,
                    vol.Required(
                        CONF_DEVICE_NAME,
                        default=entry.data[CONF_DEVICE_NAME],
                    ): str,
                }
            ),
        )
