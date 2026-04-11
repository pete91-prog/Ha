"""Config flow for Bosch Flow integration."""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlparse

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_ACCESS_TOKEN
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschFlowAPI, BoschFlowApiError, BoschFlowAuthError
from .const import CONF_BIKE_ID, CONF_BIKE_NAME, CONF_REFRESH_TOKEN, DOMAIN

CONF_CODE = "code"


def _build_bike_name(bike: dict[str, Any]) -> str:
    """Build a human friendly bike name."""
    attrs = bike.get("attributes", {})
    brand = attrs.get("brandName", "Bosch eBike")
    drive_unit_name = (attrs.get("driveUnit") or {}).get("productName")
    frame_number = attrs.get("frameNumber")

    if drive_unit_name:
        return f"{brand} ({drive_unit_name})"
    if frame_number and len(frame_number) >= 4:
        return f"{brand} (...{frame_number[-4:]})"
    return brand


class BoschFlowConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle Bosch Flow config flow."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize flow state."""
        self._bikes: list[dict[str, Any]] = []
        self._code_challenge: str | None = None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Begin OAuth process and show auth instructions."""
        code_verifier, code_challenge = BoschFlowAPI.generate_pkce_pair()
        self.context["code_verifier"] = code_verifier
        self._code_challenge = code_challenge
        auth_url = BoschFlowAPI.build_auth_url(code_challenge)

        return self.async_show_form(
            step_id="auth",
            description_placeholders={"auth_url": auth_url},
            data_schema=vol.Schema({vol.Required(CONF_CODE): str}),
        )

    async def async_step_auth(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Accept pasted authorization code and fetch bikes."""
        if user_input is None:
            return self.async_abort(reason="missing_code")

        code_input = user_input[CONF_CODE].strip()
        if "code=" in code_input:
            query_params = parse_qs(urlparse(code_input).query)
            code_values = query_params.get("code")
            if not code_values:
                return self.async_abort(reason="missing_code")
            code_input = code_values[0]

        verifier = self.context.get("code_verifier")
        if not verifier:
            return self.async_abort(reason="missing_verifier")

        errors: dict[str, str] = {}
        try:
            api = BoschFlowAPI(async_get_clientsession(self.hass))
            await api.exchange_code_for_token(code_input, verifier)
            self._bikes = await api.get_bikes()

            if not self._bikes:
                errors["base"] = "no_bikes"
            else:
                self.context["access_token"] = api.access_token
                self.context["refresh_token"] = api.refresh_token
                if len(self._bikes) == 1:
                    bike = self._bikes[0]
                    bike_id = bike["id"]
                    bike_name = _build_bike_name(bike)

                    await self.async_set_unique_id(bike_id)
                    self._abort_if_unique_id_configured()

                    return self.async_create_entry(
                        title=bike_name,
                        data={
                            CONF_ACCESS_TOKEN: api.access_token,
                            CONF_REFRESH_TOKEN: api.refresh_token,
                            CONF_BIKE_ID: bike_id,
                            CONF_BIKE_NAME: bike_name,
                        },
                    )
                return await self.async_step_select_bike()
        except BoschFlowAuthError:
            errors["base"] = "auth_error"
        except BoschFlowApiError:
            errors["base"] = "api_error"
        except Exception:  # pylint: disable=broad-except
            errors["base"] = "unknown"

        auth_url = BoschFlowAPI.build_auth_url(self._code_challenge or "")
        return self.async_show_form(
            step_id="auth",
            description_placeholders={"auth_url": auth_url},
            data_schema=vol.Schema({vol.Required(CONF_CODE): str}),
            errors=errors,
        )

    async def async_step_select_bike(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Prompt user to choose bike when account has multiple bikes."""
        if user_input is not None:
            bike_id = user_input[CONF_BIKE_ID]
            bike = next((item for item in self._bikes if item["id"] == bike_id), None)
            if bike is None:
                return self.async_abort(reason="bike_not_found")
            bike_name = _build_bike_name(bike)

            await self.async_set_unique_id(bike_id)
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title=bike_name,
                data={
                    CONF_ACCESS_TOKEN: self.context["access_token"],
                    CONF_REFRESH_TOKEN: self.context["refresh_token"],
                    CONF_BIKE_ID: bike_id,
                    CONF_BIKE_NAME: bike_name,
                },
            )

        bike_options = {bike["id"]: _build_bike_name(bike) for bike in self._bikes}
        return self.async_show_form(
            step_id="select_bike",
            data_schema=vol.Schema({vol.Required(CONF_BIKE_ID): vol.In(bike_options)}),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> "BoschFlowOptionsFlow":
        """Return options flow handler."""
        return BoschFlowOptionsFlow(config_entry)


class BoschFlowOptionsFlow(config_entries.OptionsFlow):
    """Handle Bosch Flow options."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Store config entry."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """No custom options yet; keep options flow for extensibility."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(step_id="init", data_schema=vol.Schema({}))
