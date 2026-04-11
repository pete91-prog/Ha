"""Config flow for Bosch eBike Flow integration."""
from __future__ import annotations

import logging
from typing import Any
from urllib.parse import parse_qs, urlparse

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_ACCESS_TOKEN
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    BoschEBikeFlowAPI,
    BoschEBikeFlowAuthError,
    BoschEBikeFlowError,
    build_auth_url,
    generate_pkce_pair,
)
from .const import (
    CONF_BIKE_ID,
    CONF_BIKE_NAME,
    CONF_REFRESH_TOKEN,
    CTX_ACCESS_TOKEN,
    CTX_CODE_CHALLENGE,
    CTX_CODE_VERIFIER,
    CTX_REFRESH_TOKEN,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def _bike_display_name(bike: dict[str, Any]) -> str:
    """Build a human-readable label for a bike entry."""
    attrs = bike.get("attributes", {}) or {}
    brand = attrs.get("brandName") or "eBike"
    drive_unit = attrs.get("driveUnit") or {}
    du_name = drive_unit.get("productName")
    frame = attrs.get("frameNumber")

    if du_name:
        return f"{brand} ({du_name})"
    if frame and len(frame) >= 4:
        return f"{brand} (…{frame[-4:]})"
    return brand


class BoschEBikeFlowConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Multi-step config flow: generate PKCE → user authenticates → select bike."""

    VERSION = 1

    def __init__(self) -> None:
        self._bikes: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Step 1: generate PKCE pair and show auth URL
    # ------------------------------------------------------------------

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        code_verifier, code_challenge = generate_pkce_pair()
        auth_url = build_auth_url(code_challenge)

        self.context[CTX_CODE_VERIFIER] = code_verifier
        self.context[CTX_CODE_CHALLENGE] = code_challenge

        return self.async_show_form(
            step_id="auth",
            description_placeholders={"auth_url": auth_url},
            data_schema=vol.Schema({vol.Required("code"): str}),
        )

    # ------------------------------------------------------------------
    # Step 2: user pastes the redirect URL / auth code
    # ------------------------------------------------------------------

    async def async_step_auth(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is None:
            return self.async_abort(reason="missing_code")

        raw = user_input["code"].strip()

        # Accept full redirect URL or bare code
        if "code=" in raw:
            qs = parse_qs(urlparse(raw).query)
            codes = qs.get("code")
            if not codes:
                return self.async_abort(reason="invalid_code")
            raw = codes[0]

        code_verifier = self.context.get(CTX_CODE_VERIFIER)
        code_challenge = self.context.get(CTX_CODE_CHALLENGE)
        if not code_verifier:
            return self.async_abort(reason="missing_verifier")

        errors: dict[str, str] = {}

        try:
            session = async_get_clientsession(self.hass)
            api = BoschEBikeFlowAPI(session)
            await api.exchange_code_for_token(raw, code_verifier)

            self._bikes = await api.get_bikes()
            if not self._bikes:
                errors["base"] = "no_bikes"
            else:
                self.context[CTX_ACCESS_TOKEN] = api.access_token
                self.context[CTX_REFRESH_TOKEN] = api.refresh_token

                if len(self._bikes) == 1:
                    return self._create_entry_for_bike(api, self._bikes[0])

                return await self.async_step_select_bike()

        except BoschEBikeFlowAuthError as err:
            _LOGGER.error("Bosch eBike Flow auth error: %s", err)
            errors["base"] = "auth_error"
        except BoschEBikeFlowError as err:
            _LOGGER.error("Bosch eBike Flow API error: %s", err)
            errors["base"] = "api_error"
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Unexpected error during Bosch eBike Flow auth")
            errors["base"] = "unknown"

        # Regenerate auth URL (PKCE pair is still valid from context)
        auth_url = build_auth_url(code_challenge)
        return self.async_show_form(
            step_id="auth",
            description_placeholders={"auth_url": auth_url},
            data_schema=vol.Schema({vol.Required("code"): str}),
            errors=errors,
        )

    # ------------------------------------------------------------------
    # Step 3 (optional): pick one bike from multiple
    # ------------------------------------------------------------------

    async def async_step_select_bike(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            bike_id = user_input[CONF_BIKE_ID]
            bike = next((b for b in self._bikes if b["id"] == bike_id), None)
            if not bike:
                return self.async_abort(reason="bike_not_found")

            session = async_get_clientsession(self.hass)
            api = BoschEBikeFlowAPI(
                session,
                access_token=self.context[CTX_ACCESS_TOKEN],
                refresh_token=self.context[CTX_REFRESH_TOKEN],
            )
            return self._create_entry_for_bike(api, bike)

        options = {b["id"]: _bike_display_name(b) for b in self._bikes}
        return self.async_show_form(
            step_id="select_bike",
            data_schema=vol.Schema({vol.Required(CONF_BIKE_ID): vol.In(options)}),
        )

    # ------------------------------------------------------------------
    # Helper
    # ------------------------------------------------------------------

    def _create_entry_for_bike(
        self, api: BoschEBikeFlowAPI, bike: dict[str, Any]
    ) -> FlowResult:
        bike_id: str = bike["id"]
        bike_name = _bike_display_name(bike)

        return self.async_create_entry(
            title=bike_name,
            data={
                CONF_ACCESS_TOKEN: api.access_token,
                CONF_REFRESH_TOKEN: api.refresh_token,
                CONF_BIKE_ID: bike_id,
                CONF_BIKE_NAME: bike_name,
            },
        )

    # ------------------------------------------------------------------
    # Options flow stub (for future per-bike settings)
    # ------------------------------------------------------------------

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> config_entries.OptionsFlow:
        return BoschEBikeFlowOptionsFlow(config_entry)


class BoschEBikeFlowOptionsFlow(config_entries.OptionsFlow):
    """Placeholder options flow – reserved for future scan-interval tuning."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(step_id="init", data_schema=vol.Schema({}))
