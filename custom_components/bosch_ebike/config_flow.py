"""Config flow for Bosch eBike Flow."""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlparse

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_ACCESS_TOKEN
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschEBikeAPI, BoschEBikeAPIError, BoschEBikeAuthError
from .const import CONF_BIKE_ID, CONF_BIKE_NAME, CONF_CODE, CONF_REFRESH_TOKEN, DOMAIN


def _build_bike_name(bike: dict[str, Any]) -> str:
    """Build a readable bike name from Bosch payload data."""
    attributes = bike.get("attributes", {})
    brand_name = attributes.get("brandName") or "Bosch eBike"
    drive_unit_name = (attributes.get("driveUnit") or {}).get("productName")
    frame_number = attributes.get("frameNumber")

    if drive_unit_name:
        return f"{brand_name} ({drive_unit_name})"
    if frame_number and len(frame_number) >= 4:
        return f"{brand_name} (...{frame_number[-4:]})"
    return brand_name


def _extract_authorization_code(value: str) -> str | None:
    """Accept either the code itself or the full redirect URL."""
    candidate = value.strip()
    if not candidate:
        return None

    if "code=" not in candidate:
        return candidate

    parsed = urlparse(candidate)
    code_values = parse_qs(parsed.query).get("code")
    if code_values:
        return code_values[0]
    return None


class BoschEBikeConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Bosch eBike."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._code_verifier: str | None = None
        self._code_challenge: str | None = None
        self._bikes: list[dict[str, Any]] = []
        self._access_token: str | None = None
        self._refresh_token: str | None = None

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Start the Bosch authentication flow."""
        if not self._code_verifier or not self._code_challenge:
            self._code_verifier, self._code_challenge = BoschEBikeAPI.generate_pkce_pair()

        return self.async_show_form(
            step_id="auth",
            description_placeholders={
                "auth_url": BoschEBikeAPI.build_auth_url(self._code_challenge)
            },
            data_schema=vol.Schema({vol.Required(CONF_CODE): str}),
        )

    async def async_step_auth(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Handle Bosch authorization code entry."""
        errors: dict[str, str] = {}

        if user_input is not None:
            auth_code = _extract_authorization_code(user_input[CONF_CODE])
            if not auth_code or not self._code_verifier:
                errors["base"] = "missing_code"
            else:
                api = BoschEBikeAPI(async_get_clientsession(self.hass))
                try:
                    await api.exchange_code_for_token(auth_code, self._code_verifier)
                    self._bikes = await api.get_bikes()
                except BoschEBikeAuthError:
                    errors["base"] = "auth_error"
                except BoschEBikeAPIError:
                    errors["base"] = "api_error"
                except Exception:  # pragma: no cover - defensive HA flow guard
                    errors["base"] = "unknown"
                else:
                    if not self._bikes:
                        errors["base"] = "no_bikes"
                    else:
                        self._access_token = api.access_token
                        self._refresh_token = api.refresh_token

                        if len(self._bikes) == 1:
                            return await self._create_entry_for_bike(self._bikes[0])
                        return await self.async_step_select_bike()

        return self.async_show_form(
            step_id="auth",
            description_placeholders={
                "auth_url": BoschEBikeAPI.build_auth_url(self._code_challenge or "")
            },
            data_schema=vol.Schema({vol.Required(CONF_CODE): str}),
            errors=errors,
        )

    async def async_step_select_bike(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Allow the user to choose one bike from the account."""
        if user_input is not None:
            bike_id = user_input[CONF_BIKE_ID]
            selected = next((bike for bike in self._bikes if bike.get("id") == bike_id), None)
            if selected is None:
                return self.async_show_form(
                    step_id="select_bike",
                    data_schema=self._bike_selection_schema(),
                    errors={"base": "bike_not_found"},
                )
            return await self._create_entry_for_bike(selected)

        return self.async_show_form(
            step_id="select_bike",
            data_schema=self._bike_selection_schema(),
        )

    def _bike_selection_schema(self) -> vol.Schema:
        """Return the bike-picker form schema."""
        options = {
            bike["id"]: _build_bike_name(bike)
            for bike in self._bikes
            if bike.get("id") is not None
        }
        return vol.Schema({vol.Required(CONF_BIKE_ID): vol.In(options)})

    async def _create_entry_for_bike(self, bike: dict[str, Any]) -> FlowResult:
        """Create the config entry for a selected bike."""
        bike_id = bike["id"]
        bike_name = _build_bike_name(bike)

        await self.async_set_unique_id(bike_id)
        self._abort_if_unique_id_configured()

        return self.async_create_entry(
            title=bike_name,
            data={
                CONF_ACCESS_TOKEN: self._access_token,
                CONF_REFRESH_TOKEN: self._refresh_token,
                CONF_BIKE_ID: bike_id,
                CONF_BIKE_NAME: bike_name,
            },
        )
