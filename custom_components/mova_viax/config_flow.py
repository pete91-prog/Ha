"""Config flow for the MOVA ViAX integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    MovaViaxAPI,
    MovaViaxApiError,
    MovaViaxAuthError,
    device_display_name,
    tenant_id_for_brand,
)
from .const import (
    BRAND_DREAME,
    BRAND_MOVA,
    CONF_BIND_DOMAIN,
    CONF_BRAND,
    CONF_COUNTRY,
    CONF_DEVICE_ID,
    CONF_DEVICE_MODEL,
    CONF_DEVICE_NAME,
    CONF_REFRESH_TOKEN,
    CONF_REGION,
    CONF_SCAN_INTERVAL,
    CONF_TENANT_ID,
    CONF_UID,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    REGIONS,
)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): str,
        vol.Required(CONF_BRAND, default=BRAND_MOVA): vol.In(
            {BRAND_MOVA: "MOVA (MOVAhome)", BRAND_DREAME: "Dreame (Dreamehome)"}
        ),
        vol.Required(CONF_REGION, default="eu"): vol.In(
            {
                "eu": "Europe",
                "us": "North America",
                "cn": "China",
                "sg": "Asia (Singapore)",
            }
        ),
    }
)


class MovaViaxConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle MOVA ViAX setup."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize flow state."""
        self._api: MovaViaxAPI | None = None
        self._mowers: list[dict[str, Any]] = []
        self._user_input: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Collect MOVAhome credentials and discover mowers."""
        errors: dict[str, str] = {}
        if user_input is not None:
            session = async_get_clientsession(self.hass)
            region = user_input[CONF_REGION]
            api = MovaViaxAPI(
                session,
                username=user_input[CONF_USERNAME].strip(),
                password=user_input[CONF_PASSWORD],
                brand=user_input[CONF_BRAND],
                region=region,
                country=REGIONS[region]["country"],
                tenant_id=tenant_id_for_brand(user_input[CONF_BRAND]),
            )
            try:
                await api.async_login()
                mowers = await api.async_get_mowers()
            except MovaViaxAuthError:
                errors["base"] = "invalid_auth"
            except MovaViaxApiError:
                errors["base"] = "cannot_connect"
            except Exception:  # pylint: disable=broad-except
                errors["base"] = "unknown"
            else:
                if not mowers:
                    errors["base"] = "no_devices"
                else:
                    self._api = api
                    self._mowers = mowers
                    self._user_input = user_input
                    if len(mowers) == 1:
                        return await self._async_create_from_device(mowers[0])
                    return await self.async_step_select_device()

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_select_device(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Let the user pick a mower when several are bound."""
        if user_input is not None:
            device_id = str(user_input[CONF_DEVICE_ID])
            device = next(
                (item for item in self._mowers if str(item.get("did")) == device_id),
                None,
            )
            if device is None:
                return self.async_abort(reason="device_not_found")
            return await self._async_create_from_device(device)

        options = {
            str(device.get("did")): device_display_name(device) for device in self._mowers
        }
        return self.async_show_form(
            step_id="select_device",
            data_schema=vol.Schema({vol.Required(CONF_DEVICE_ID): vol.In(options)}),
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> FlowResult:
        """Re-authenticate after a password change."""
        self._user_input = dict(entry_data)
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Collect an updated password during reauth."""
        errors: dict[str, str] = {}
        if user_input is not None:
            session = async_get_clientsession(self.hass)
            region = self._user_input.get(CONF_REGION, "eu")
            api = MovaViaxAPI(
                session,
                username=user_input.get(CONF_USERNAME, self._user_input.get(CONF_USERNAME, "")),
                password=user_input[CONF_PASSWORD],
                brand=self._user_input.get(CONF_BRAND, BRAND_MOVA),
                region=region,
                country=self._user_input.get(CONF_COUNTRY, REGIONS[region]["country"]),
                tenant_id=self._user_input.get(CONF_TENANT_ID, tenant_id_for_brand(BRAND_MOVA)),
            )
            try:
                await api.async_login()
            except MovaViaxAuthError:
                errors["base"] = "invalid_auth"
            except MovaViaxApiError:
                errors["base"] = "cannot_connect"
            else:
                entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
                if entry is None:
                    return self.async_abort(reason="reauth_successful")
                data = {
                    **entry.data,
                    CONF_USERNAME: api.username,
                    CONF_PASSWORD: api.password,
                    CONF_REFRESH_TOKEN: api.refresh_token,
                    CONF_UID: api.uid,
                    CONF_TENANT_ID: api.tenant_id,
                    "access_token": api.access_token,
                }
                return self.async_update_reload_and_abort(entry, data=data)

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_USERNAME, default=self._user_input.get(CONF_USERNAME, "")
                    ): str,
                    vol.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
        )

    async def _async_create_from_device(self, device: dict[str, Any]) -> FlowResult:
        """Create a config entry for one discovered mower."""
        assert self._api is not None
        device_id = str(device.get("did"))
        await self.async_set_unique_id(device_id)
        self._abort_if_unique_id_configured()
        name = device_display_name(device)
        return self.async_create_entry(
            title=name,
            data={
                CONF_USERNAME: self._api.username,
                CONF_PASSWORD: self._api.password,
                CONF_BRAND: self._api.brand,
                CONF_REGION: self._api.region,
                CONF_COUNTRY: self._api.country,
                CONF_DEVICE_ID: device_id,
                CONF_DEVICE_NAME: name,
                CONF_DEVICE_MODEL: device.get("model"),
                CONF_BIND_DOMAIN: device.get("bindDomain"),
                CONF_REFRESH_TOKEN: self._api.refresh_token,
                CONF_UID: self._api.uid,
                CONF_TENANT_ID: self._api.tenant_id,
                "access_token": self._api.access_token,
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> MovaViaxOptionsFlow:
        """Return the options flow."""
        return MovaViaxOptionsFlow(config_entry)


class MovaViaxOptionsFlow(config_entries.OptionsFlow):
    """Handle MOVA ViAX options."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Store the config entry."""
        self._config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Set the cloud polling interval."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = self._config_entry.options.get(
            CONF_SCAN_INTERVAL, int(DEFAULT_SCAN_INTERVAL.total_seconds())
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SCAN_INTERVAL, default=current): vol.All(
                        vol.Coerce(int), vol.Range(min=15, max=600)
                    )
                }
            ),
        )
