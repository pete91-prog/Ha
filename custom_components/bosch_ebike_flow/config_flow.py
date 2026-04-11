"""Config flow for Bosch eBike Flow integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.core import callback

from .api import (
    BoschFlowApi,
    BoschFlowApiAuthError,
    BoschFlowApiError,
    extract_code_from_callback,
)
from .const import (
    CONF_AUTH_CALLBACK_URL,
    CONF_BIKE_ID,
    CONF_BIKE_NAME,
    CONF_SCAN_INTERVAL_MINUTES,
    CONFIG_MINOR_VERSION,
    CONFIG_VERSION,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
    MIN_SCAN_INTERVAL_MINUTES,
    TOKEN_KEY,
)
from .models import TokenSet

_LOGGER = logging.getLogger(__name__)


class BoschEbikeFlowConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Bosch eBike Flow."""

    VERSION = CONFIG_VERSION
    MINOR_VERSION = CONFIG_MINOR_VERSION

    def __init__(self) -> None:
        self._api: BoschFlowApi | None = None
        self._code_verifier: str | None = None
        self._code_challenge: str | None = None
        self._bikes: list[dict[str, Any]] = []
        self._token: TokenSet | None = None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show auth URL and request callback URL/code."""
        session = async_get_clientsession(self.hass)
        self._api = BoschFlowApi(session)
        self._code_verifier, self._code_challenge = self._api.generate_pkce_pair()
        auth_url = self._api.build_auth_url(self._code_challenge)

        return self.async_show_form(
            step_id="auth",
            description_placeholders={"auth_url": auth_url},
            data_schema=vol.Schema({vol.Required(CONF_AUTH_CALLBACK_URL): str}),
        )

    async def async_step_auth(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle callback URL/code submission."""
        if user_input is None:
            return self.async_abort(reason="unknown")
        if not self._api or not self._code_verifier:
            return self.async_abort(reason="unknown")

        errors: dict[str, str] = {}
        code_or_url = user_input[CONF_AUTH_CALLBACK_URL]

        try:
            code = extract_code_from_callback(code_or_url)
        except ValueError:
            errors["base"] = "invalid_code"
            return self._auth_form(errors)

        try:
            self._token = await self._api.exchange_code_for_token(
                authorization_code=code,
                code_verifier=self._code_verifier,
            )
            self._bikes = await self._api.get_bikes(self._token.access_token)
        except BoschFlowApiAuthError as err:
            _LOGGER.error("Authentication failed: %s", err)
            errors["base"] = "auth_error"
            return self._auth_form(errors)
        except BoschFlowApiError as err:
            _LOGGER.error("Bosch API request failed: %s", err)
            errors["base"] = "api_error"
            return self._auth_form(errors)
        except Exception as err:  # noqa: BLE001
            _LOGGER.exception("Unexpected setup error: %s", err)
            errors["base"] = "unknown"
            return self._auth_form(errors)

        if not self._bikes:
            errors["base"] = "no_bikes"
            return self._auth_form(errors)

        if len(self._bikes) == 1:
            return await self._create_entry_for_bike(self._bikes[0])
        return await self.async_step_select_bike()

    async def async_step_select_bike(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle bike selection."""
        if user_input is not None:
            bike_id = user_input[CONF_BIKE_ID]
            bike = next((item for item in self._bikes if item.get("id") == bike_id), None)
            if bike is None:
                return self.async_abort(reason="unknown")
            return await self._create_entry_for_bike(bike)

        options = {
            bike["id"]: self._bike_name_from_summary(bike)
            for bike in self._bikes
            if bike.get("id")
        }
        return self.async_show_form(
            step_id="select_bike",
            data_schema=vol.Schema({vol.Required(CONF_BIKE_ID): vol.In(options)}),
        )

    def _auth_form(self, errors: dict[str, str]) -> FlowResult:
        assert self._api is not None
        assert self._code_challenge is not None
        auth_url = self._api.build_auth_url(self._code_challenge)
        return self.async_show_form(
            step_id="auth",
            description_placeholders={"auth_url": auth_url},
            data_schema=vol.Schema({vol.Required(CONF_AUTH_CALLBACK_URL): str}),
            errors=errors,
        )

    async def _create_entry_for_bike(self, bike: dict[str, Any]) -> FlowResult:
        assert self._token is not None
        bike_id = str(bike["id"])
        bike_name = self._bike_name_from_summary(bike)
        await self.async_set_unique_id(bike_id)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=bike_name,
            data={
                CONF_BIKE_ID: bike_id,
                CONF_BIKE_NAME: bike_name,
                TOKEN_KEY: self._token.as_dict(),
            },
        )

    @staticmethod
    def _bike_name_from_summary(bike: dict[str, Any]) -> str:
        attrs = bike.get("attributes", {})
        return (
            attrs.get("name")
            or " ".join(
                part for part in [attrs.get("brandName"), attrs.get("modelName")] if part
            )
            or bike.get("id")
            or "Bosch eBike"
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        """Return options flow."""
        return BoschEbikeFlowOptionsFlow(config_entry)


class BoschEbikeFlowOptionsFlow(config_entries.OptionsFlow):
    """Options flow for Bosch eBike Flow."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        if user_input is not None:
            minutes = max(
                int(user_input[CONF_SCAN_INTERVAL_MINUTES]),
                MIN_SCAN_INTERVAL_MINUTES,
            )
            return self.async_create_entry(
                title="",
                data={CONF_SCAN_INTERVAL_MINUTES: minutes},
            )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_SCAN_INTERVAL_MINUTES,
                        default=self._config_entry.options.get(
                            CONF_SCAN_INTERVAL_MINUTES,
                            DEFAULT_SCAN_INTERVAL_MINUTES,
                        ),
                    ): int
                }
            ),
        )
