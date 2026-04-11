"""Config flow: PKCE + manual auth code (Flow app OAuth)."""

from __future__ import annotations

import logging
import time
from numbers import Number
from typing import Any, Final
from urllib.parse import parse_qs, urlparse

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry, OptionsFlow
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschFlowAIOAPI, BoschFlowAPIError, BoschFlowAuthError
from .const import (
    CONF_BIKE_ID,
    CONF_BIKE_NAME,
    CONF_BIKE_PASS,
    CONFIG_MINOR_VERSION,
    CONFIG_VERSION,
    DEFAULT_SCAN_INTERVAL_MIN,
    DOMAIN,
    MIN_SCAN_INTERVAL_MIN,
    OAUTH_TOKEN_KEY,
)
from .data import build_bike_display_name

_LOGGER = logging.getLogger(__name__)

CONF_CODE: Final = "code"


async def _bike_pass_summary(api: BoschFlowAIOAPI, bike_id: str) -> dict[str, Any] | None:
    src = await api.get_bike_pass(bike_id)
    if src and src.get("frameNumber"):
        return {"frame": src["frameNumber"], "created_at": src.get("createdAt")}
    return None


class BoschFlowConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Bosch Flow integration config flow."""

    VERSION = CONFIG_VERSION
    MINOR_VERSION = CONFIG_MINOR_VERSION

    def __init__(self) -> None:
        self._code_verifier: str | None = None
        self._code_challenge: str | None = None
        self._bikes: list[dict[str, Any]] = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        self._code_verifier, self._code_challenge = BoschFlowAIOAPI.generate_pkce_pair()
        auth_url = BoschFlowAIOAPI.build_auth_url(self._code_challenge)
        self.context["code_verifier"] = self._code_verifier
        return self.async_show_form(
            step_id="auth",
            description_placeholders={"auth_url": auth_url},
            data_schema=vol.Schema({vol.Required(CONF_CODE): str}),
        )

    async def async_step_auth(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is None:
            return self.async_abort(reason="missing_code")

        code = user_input[CONF_CODE].strip()
        if "code=" in code:
            parsed = parse_qs(urlparse(code).query)
            if "code" not in parsed:
                return self.async_abort(reason="missing_code")
            code = parsed["code"][0]

        code_verifier = self.context.get("code_verifier")
        if not code_verifier:
            return self.async_abort(reason="missing_verifier")

        errors: dict[str, str] = {}
        try:
            api = BoschFlowAIOAPI(session=async_get_clientsession(self.hass))
            token_data = await api.exchange_code_for_token(code, code_verifier)

            try:
                expires_in = int(token_data["expires_in"])
            except (KeyError, TypeError, ValueError):
                return self.async_abort(reason="oauth_error")

            token_data["expires_at"] = time.time() + expires_in

            if "refresh_expires_in" in token_data:
                try:
                    ref_in = int(token_data["refresh_expires_in"])
                    if ref_in > 0:
                        token_data["refresh_expires_at"] = time.time() + ref_in
                except (TypeError, ValueError):
                    pass

            self._bikes = await api.get_bikes()
            if not self._bikes:
                errors["base"] = "no_bikes"
            else:
                self.context[OAUTH_TOKEN_KEY] = token_data.copy()
                self.context["setup_api"] = api

                if len(self._bikes) == 1:
                    bike = self._bikes[0]
                    bike_id = bike["id"]
                    bike_name = build_bike_display_name(bike)
                    bike_pass = await _bike_pass_summary(api, bike_id)
                    return self.async_create_entry(
                        title=bike_name,
                        data={
                            CONF_BIKE_ID: bike_id,
                            CONF_BIKE_NAME: bike_name,
                            CONF_BIKE_PASS: bike_pass,
                            OAUTH_TOKEN_KEY: self.context[OAUTH_TOKEN_KEY],
                        },
                    )

                return await self.async_step_select_bike()

        except BoschFlowAuthError:
            _LOGGER.exception("Bosch Flow authentication failed")
            errors["base"] = "auth_error"
        except BoschFlowAPIError:
            _LOGGER.exception("Bosch Flow API error during setup")
            errors["base"] = "api_error"
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Unexpected error during Bosch Flow setup")
            errors["base"] = "unknown"

        auth_url = BoschFlowAIOAPI.build_auth_url(self._code_challenge)
        return self.async_show_form(
            step_id="auth",
            description_placeholders={"auth_url": auth_url},
            data_schema=vol.Schema({vol.Required(CONF_CODE): str}),
            errors=errors,
        )

    async def async_step_select_bike(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            bike_id = user_input[CONF_BIKE_ID]
            bike = next((b for b in self._bikes if b["id"] == bike_id), None)
            if not bike:
                return self.async_abort(reason="bike_not_found")
            bike_name = build_bike_display_name(bike)
            api: BoschFlowAIOAPI | None = self.context.get("setup_api")
            bike_pass = await _bike_pass_summary(api, bike_id) if api else None
            return self.async_create_entry(
                title=bike_name,
                data={
                    CONF_BIKE_ID: bike_id,
                    CONF_BIKE_NAME: bike_name,
                    CONF_BIKE_PASS: bike_pass,
                    OAUTH_TOKEN_KEY: self.context.get(OAUTH_TOKEN_KEY, {}),
                },
            )

        options = {
            b["id"]: build_bike_display_name(b) for b in self._bikes if "id" in b
        }
        return self.async_show_form(
            step_id="select_bike",
            data_schema=vol.Schema({vol.Required(CONF_BIKE_ID): vol.In(options)}),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return BoschFlowOptionsFlow(config_entry)


class BoschFlowOptionsFlow(OptionsFlow):
    """Polling interval options."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            if CONF_SCAN_INTERVAL in user_input and isinstance(
                user_input[CONF_SCAN_INTERVAL], Number
            ):
                user_input[CONF_SCAN_INTERVAL] = max(
                    int(user_input[CONF_SCAN_INTERVAL]), MIN_SCAN_INTERVAL_MIN
                )
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_SCAN_INTERVAL,
                        default=self._entry.options.get(
                            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MIN
                        ),
                    ): int
                }
            ),
        )
