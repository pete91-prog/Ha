"""Config flow for the Bosch eBike Flow integration."""
from __future__ import annotations

import logging
from typing import Any
from urllib.parse import parse_qs, urlparse

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_ACCESS_TOKEN
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschEBikeAPI, BoschEBikeAPIError, BoschEBikeAuthError
from .const import CONF_BIKE_ID, CONF_BIKE_NAME, CONF_CODE, CONF_REFRESH_TOKEN, DOMAIN

_LOGGER = logging.getLogger(__name__)


def _build_bike_name(bike: dict[str, Any]) -> str:
    attrs = bike.get("attributes", {})
    brand = attrs.get("brandName", "eBike")
    du_name = (attrs.get("driveUnit") or {}).get("productName")
    frame = attrs.get("frameNumber")

    if du_name:
        return f"{brand} ({du_name})"
    if frame and len(frame) >= 4:
        return f"{brand} (...{frame[-4:]})"
    return brand


class BoschEBikeConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Bosch eBike Flow."""

    VERSION = 1

    def __init__(self) -> None:
        self._code_verifier: str | None = None
        self._code_challenge: str | None = None
        self._bikes: list[dict[str, Any]] = []
        self._api: BoschEBikeAPI | None = None

    # ----- Step 1: show the auth URL -----

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        self._code_verifier, self._code_challenge = BoschEBikeAPI.generate_pkce_pair()
        auth_url = BoschEBikeAPI.build_auth_url(self._code_challenge)

        return self.async_show_form(
            step_id="auth",
            description_placeholders={"auth_url": auth_url},
            data_schema=vol.Schema({vol.Required(CONF_CODE): str}),
        )

    # ----- Step 2: exchange code for tokens, fetch bike list -----

    async def async_step_auth(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is None:
            return self.async_abort(reason="missing_code")

        code = user_input[CONF_CODE].strip()

        # Accept a full redirect URL or just the bare code
        if "code=" in code:
            parsed = parse_qs(urlparse(code).query)
            # Handle the custom-scheme URLs where everything is in the path
            if "code" not in parsed:
                # e.g. onebikeapp-ios://…/oauth2redirect?state=…&code=XYZ
                for part in code.split("&"):
                    if part.startswith("code="):
                        code = part.split("=", 1)[1]
                        break
                    kv = part.split("=", 1)
                    if len(kv) == 2 and kv[0].endswith("code"):
                        code = kv[1]
                        break
            else:
                code = parsed["code"][0]

        errors: dict[str, str] = {}

        try:
            session = async_get_clientsession(self.hass)
            self._api = BoschEBikeAPI(session)
            await self._api.exchange_code_for_token(code, self._code_verifier)

            self._bikes = await self._api.get_bikes()
            if not self._bikes:
                errors["base"] = "no_bikes"

        except BoschEBikeAuthError:
            errors["base"] = "auth_error"
        except BoschEBikeAPIError:
            errors["base"] = "api_error"
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Unexpected error during auth")
            errors["base"] = "unknown"

        if errors:
            auth_url = BoschEBikeAPI.build_auth_url(self._code_challenge)
            return self.async_show_form(
                step_id="auth",
                description_placeholders={"auth_url": auth_url},
                data_schema=vol.Schema({vol.Required(CONF_CODE): str}),
                errors=errors,
            )

        if len(self._bikes) == 1:
            return self._create_entry(self._bikes[0])

        return await self.async_step_select_bike()

    # ----- Step 3 (optional): pick a bike when >1 found -----

    async def async_step_select_bike(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            bike_id = user_input[CONF_BIKE_ID]
            bike = next((b for b in self._bikes if b["id"] == bike_id), None)
            if not bike:
                return self.async_abort(reason="bike_not_found")
            return self._create_entry(bike)

        options = {b["id"]: _build_bike_name(b) for b in self._bikes}
        return self.async_show_form(
            step_id="select_bike",
            data_schema=vol.Schema({vol.Required(CONF_BIKE_ID): vol.In(options)}),
        )

    # ----- helpers -----

    def _create_entry(self, bike: dict[str, Any]) -> FlowResult:
        bike_id = bike["id"]
        bike_name = _build_bike_name(bike)
        return self.async_create_entry(
            title=bike_name,
            data={
                CONF_ACCESS_TOKEN: self._api.access_token,
                CONF_REFRESH_TOKEN: self._api.refresh_token,
                CONF_BIKE_ID: bike_id,
                CONF_BIKE_NAME: bike_name,
            },
        )
