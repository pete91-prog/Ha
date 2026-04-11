"""Config flow for Bosch eBike Flow."""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlparse

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschEBikeAPI, BoschEBikeAPIError, BoschEBikeAuthError
from .const import (
    CONFIG_MINOR_VERSION,
    CONFIG_VERSION,
    CONF_BIKE_ID,
    CONF_BIKE_NAME,
    CONF_CODE,
    CONF_CODE_VERIFIER,
    CONF_SCAN_INTERVAL_MINUTES,
    CONF_TOKEN,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MIN_SCAN_INTERVAL,
)
from .helpers import build_bike_name


class BoschEBikeConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a Bosch eBike Flow config flow."""

    VERSION = CONFIG_VERSION
    MINOR_VERSION = CONFIG_MINOR_VERSION

    def __init__(self) -> None:
        """Initialize config flow state."""
        self._api: BoschEBikeAPI | None = None
        self._bikes: list[dict[str, Any]] = []

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Start the Bosch authorization flow."""
        return await self._async_show_auth_form()

    async def async_step_auth(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Exchange the manually provided authorization code."""
        if user_input is None:
            return await self._async_show_auth_form()

        try:
            authorization_code = self._extract_authorization_code(user_input[CONF_CODE])
        except ValueError:
            return await self._async_show_auth_form(errors={"base": "missing_code"})

        code_verifier = self.context.get(CONF_CODE_VERIFIER)
        if not code_verifier:
            return await self._async_show_auth_form(errors={"base": "missing_verifier"})

        session = async_get_clientsession(self.hass)
        api = BoschEBikeAPI(session=session)

        try:
            token = await api.async_exchange_code_for_token(
                authorization_code,
                code_verifier,
            )
            self._bikes = await api.async_get_bikes()
        except BoschEBikeAuthError:
            return await self._async_show_auth_form(errors={"base": "auth_error"})
        except BoschEBikeAPIError:
            return await self._async_show_auth_form(errors={"base": "api_error"})
        if not self._bikes:
            return await self._async_show_auth_form(errors={"base": "no_bikes"})

        self._api = api
        self.context[CONF_TOKEN] = token

        if len(self._bikes) == 1:
            return await self._async_create_bike_entry(self._bikes[0])

        return await self.async_step_select_bike()

    async def async_step_select_bike(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Select a bike when the Bosch account contains multiple bikes."""
        if user_input is not None:
            selected_bike = next(
                (bike for bike in self._bikes if bike["id"] == user_input[CONF_BIKE_ID]),
                None,
            )
            if selected_bike is None:
                return self.async_abort(reason="bike_not_found")
            return await self._async_create_bike_entry(selected_bike)

        bike_options = {bike["id"]: build_bike_name(bike) for bike in self._bikes}
        return self.async_show_form(
            step_id="select_bike",
            data_schema=vol.Schema({vol.Required(CONF_BIKE_ID): vol.In(bike_options)}),
        )

    async def _async_show_auth_form(
        self,
        *,
        errors: dict[str, str] | None = None,
    ) -> FlowResult:
        """Render the Bosch authorization instructions."""
        code_verifier, code_challenge = BoschEBikeAPI.generate_pkce_pair()
        self.context[CONF_CODE_VERIFIER] = code_verifier

        return self.async_show_form(
            step_id="auth",
            description_placeholders={
                "auth_url": BoschEBikeAPI.build_auth_url(code_challenge)
            },
            data_schema=vol.Schema({vol.Required(CONF_CODE): str}),
            errors=errors or {},
        )

    @staticmethod
    def _extract_authorization_code(user_value: str) -> str:
        """Extract the auth code from either a code or a full redirect URL."""
        value = user_value.strip()
        if not value:
            raise ValueError

        if "code=" not in value:
            return value

        parsed = urlparse(value)
        query_params = parse_qs(parsed.query)
        code_values = query_params.get("code")
        if not code_values:
            raise ValueError
        return code_values[0]

    async def _async_create_bike_entry(self, bike: dict[str, Any]) -> FlowResult:
        """Create the Home Assistant config entry for a single bike."""
        bike_id = bike["id"]
        bike_name = build_bike_name(bike)

        await self.async_set_unique_id(bike_id)
        self._abort_if_unique_id_configured()

        return self.async_create_entry(
            title=bike_name,
            data={
                CONF_BIKE_ID: bike_id,
                CONF_BIKE_NAME: bike_name,
                CONF_TOKEN: self.context[CONF_TOKEN],
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        """Return the Bosch options flow."""
        return BoschEBikeOptionsFlow(config_entry)


class BoschEBikeOptionsFlow(config_entries.OptionsFlow):
    """Handle Bosch eBike Flow options."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Manage update interval options."""
        if user_input is not None:
            return self.async_create_entry(
                title="",
                data={
                    CONF_SCAN_INTERVAL_MINUTES: max(
                        int(user_input[CONF_SCAN_INTERVAL_MINUTES]),
                        MIN_SCAN_INTERVAL,
                    )
                },
            )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL_MINUTES,
                        default=self._config_entry.options.get(
                            CONF_SCAN_INTERVAL_MINUTES,
                            DEFAULT_SCAN_INTERVAL,
                        ),
                    ): vol.All(vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL)),
                }
            ),
        )
