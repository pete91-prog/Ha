"""Config flow for Bosch eBike Flow."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_ACCESS_TOKEN
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschFlowApiClient, BoschFlowApiError, BoschFlowAuthError
from .const import (
    CONF_BIKE_ID,
    CONF_BIKE_NAME,
    CONF_CODE_INPUT,
    CONF_REFRESH_TOKEN,
    CONF_TOKEN_EXPIRES_AT,
    DOMAIN,
)
from .model import build_bike_name, extract_authorization_code

_LOGGER = logging.getLogger(__name__)


class BoschFlowConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Bosch eBike Flow."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._access_token: str | None = None
        self._refresh_token: str | None = None
        self._token_expires_at: float | None = None
        self._code_verifier: str | None = None
        self._code_challenge: str | None = None
        self._bikes: list[dict[str, Any]] = []

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Start the Bosch manual OAuth flow."""
        self._code_verifier, self._code_challenge = BoschFlowApiClient.generate_pkce_pair()
        return self._show_auth_form()

    async def async_step_auth(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Receive the pasted Bosch redirect URL or auth code."""
        if user_input is None:
            return self._show_auth_form()

        authorization_code = extract_authorization_code(user_input[CONF_CODE_INPUT])
        if not authorization_code:
            return self._show_auth_form(errors={"base": "missing_code"})

        if not self._code_verifier:
            return self.async_abort(reason="missing_verifier")

        session = async_get_clientsession(self.hass)
        api = BoschFlowApiClient(session)

        try:
            await api.exchange_code_for_token(authorization_code, self._code_verifier)
            self._bikes = await api.get_bikes()

            if not self._bikes:
                return self._show_auth_form(errors={"base": "no_bikes"})

            self._access_token = api.access_token
            self._refresh_token = api.refresh_token
            self._token_expires_at = api.token_expires_at

            if len(self._bikes) == 1:
                return await self._create_entry(self._bikes[0])

            return await self.async_step_select_bike()
        except BoschFlowAuthError as err:
            _LOGGER.warning("Bosch auth failed during config flow: %s", err)
            return self._show_auth_form(errors={"base": "auth_error"})
        except BoschFlowApiError as err:
            _LOGGER.warning("Bosch API failed during config flow: %s", err)
            return self._show_auth_form(errors={"base": "api_error"})
        except Exception as err:  # pragma: no cover - defensive guard in HA flow
            _LOGGER.exception("Unexpected Bosch config flow failure: %s", err)
            return self._show_auth_form(errors={"base": "unknown"})

    async def async_step_select_bike(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Select one bike when the Bosch account has multiple bikes."""
        if user_input is not None:
            bike_id = user_input[CONF_BIKE_ID]
            bike = next((item for item in self._bikes if item.get("id") == bike_id), None)
            if bike is None:
                return self.async_abort(reason="bike_not_found")

            return await self._create_entry(bike)

        bike_options = {bike["id"]: build_bike_name(bike) for bike in self._bikes if bike.get("id")}
        return self.async_show_form(
            step_id="select_bike",
            data_schema=vol.Schema({vol.Required(CONF_BIKE_ID): vol.In(bike_options)}),
        )

    async def _create_entry(self, bike: dict[str, Any]) -> FlowResult:
        """Create a config entry for the selected bike."""
        bike_id = bike["id"]
        bike_name = build_bike_name(bike)

        await self.async_set_unique_id(bike_id)
        self._abort_if_unique_id_configured()

        return self.async_create_entry(
            title=bike_name,
            data={
                CONF_ACCESS_TOKEN: self._access_token,
                CONF_REFRESH_TOKEN: self._refresh_token,
                CONF_TOKEN_EXPIRES_AT: self._token_expires_at,
                CONF_BIKE_ID: bike_id,
                CONF_BIKE_NAME: bike_name,
            },
        )

    def _show_auth_form(self, errors: dict[str, str] | None = None) -> FlowResult:
        """Render the Bosch manual authorization form."""
        auth_url = BoschFlowApiClient.build_authorization_url(self._code_challenge or "")
        return self.async_show_form(
            step_id="auth",
            description_placeholders={"auth_url": auth_url},
            data_schema=vol.Schema({vol.Required(CONF_CODE_INPUT): str}),
            errors=errors or {},
        )
