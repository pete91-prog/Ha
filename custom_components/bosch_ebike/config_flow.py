"""Config flow for Bosch eBike Flow integration."""
import logging
import time
from typing import Any, Final
from urllib.parse import urlparse, parse_qs

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_SCAN_INTERVAL
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschEBikeAPI, BoschEBikeAuthError, BoschEBikeAPIError
from .const import (
    DOMAIN,
    CONF_BIKE_ID,
    CONF_BIKE_NAME,
    CONF_TOKEN,
    CONF_REFRESH_TOKEN,
    CONF_EXPIRES_AT,
    CONF_EXPIRES_IN,
    DEFAULT_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

CONF_CODE: Final = "code"


def _build_bike_name(bike: dict[str, Any]) -> str:
    """Build a descriptive bike name from API data."""
    attrs = bike.get("attributes", {})
    brand_name = attrs.get("brandName", "eBike")
    drive_unit = attrs.get("driveUnit", {})
    drive_unit_name = drive_unit.get("productName")
    frame_number = attrs.get("frameNumber")

    if drive_unit_name:
        return f"{brand_name} ({drive_unit_name})"
    if frame_number and len(frame_number) >= 4:
        return f"{brand_name} (...{frame_number[-4:]})"
    return brand_name


class BoschEBikeConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Bosch eBike Flow."""

    VERSION = 1

    def __init__(self) -> None:
        self._code_verifier: str | None = None
        self._code_challenge: str | None = None
        self._bikes: list[dict[str, Any]] = []
        self._token_data: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step - show auth URL."""
        self._code_verifier, self._code_challenge = BoschEBikeAPI.generate_pkce_pair()
        auth_url = BoschEBikeAPI.build_auth_url(self._code_challenge)

        return self.async_show_form(
            step_id="auth",
            description_placeholders={"auth_url": auth_url},
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_CODE): str,
                }
            ),
        )

    async def async_step_auth(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle manual authorization code entry."""
        if user_input is None:
            return self.async_abort(reason="missing_code")

        authorization_code = user_input[CONF_CODE].strip()

        if "code=" in authorization_code:
            parsed = urlparse(authorization_code)
            query_params = parse_qs(parsed.query)
            if "code" in query_params:
                authorization_code = query_params["code"][0]

        if not self._code_verifier:
            return self.async_abort(reason="missing_verifier")

        errors = {}

        try:
            api = BoschEBikeAPI(session=async_get_clientsession(self.hass))
            token_data = await api.exchange_code_for_token(
                authorization_code, self._code_verifier
            )

            expires_in = int(token_data.get(CONF_EXPIRES_IN, 7200))
            self._token_data = {
                CONF_ACCESS_TOKEN: token_data["access_token"],
                CONF_REFRESH_TOKEN: token_data.get("refresh_token", ""),
                CONF_EXPIRES_AT: time.time() + expires_in,
            }

            self._bikes = await api.get_bikes()

            if not self._bikes:
                errors["base"] = "no_bikes"
            else:
                if len(self._bikes) == 1:
                    bike = self._bikes[0]
                    bike_id = bike["id"]
                    bike_name = _build_bike_name(bike)

                    await self.async_set_unique_id(bike_id)
                    self._abort_if_unique_id_configured()

                    return self.async_create_entry(
                        title=bike_name,
                        data={
                            CONF_BIKE_ID: bike_id,
                            CONF_BIKE_NAME: bike_name,
                            CONF_TOKEN: self._token_data,
                        },
                    )
                else:
                    return await self.async_step_select_bike()

        except BoschEBikeAuthError:
            errors["base"] = "auth_error"
        except BoschEBikeAPIError:
            errors["base"] = "api_error"
        except Exception:
            _LOGGER.exception("Unexpected error during authentication")
            errors["base"] = "unknown"

        auth_url = BoschEBikeAPI.build_auth_url(self._code_challenge)
        return self.async_show_form(
            step_id="auth",
            description_placeholders={"auth_url": auth_url},
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_CODE): str,
                }
            ),
            errors=errors,
        )

    async def async_step_select_bike(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle bike selection when multiple bikes exist."""
        if user_input is not None:
            bike_id = user_input[CONF_BIKE_ID]
            bike = next((b for b in self._bikes if b["id"] == bike_id), None)

            if not bike:
                return self.async_abort(reason="bike_not_found")

            bike_name = _build_bike_name(bike)

            await self.async_set_unique_id(bike_id)
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title=bike_name,
                data={
                    CONF_BIKE_ID: bike_id,
                    CONF_BIKE_NAME: bike_name,
                    CONF_TOKEN: self._token_data,
                },
            )

        bike_options = {
            bike["id"]: _build_bike_name(bike) for bike in self._bikes
        }

        return self.async_show_form(
            step_id="select_bike",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_BIKE_ID): vol.In(bike_options),
                }
            ),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return BoschEBikeOptionsFlowHandler(config_entry)


class BoschEBikeOptionsFlowHandler(config_entries.OptionsFlow):
    """Handle options flow for Bosch eBike."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._options = dict(config_entry.options)

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            if CONF_SCAN_INTERVAL in user_input:
                user_input[CONF_SCAN_INTERVAL] = max(
                    int(user_input[CONF_SCAN_INTERVAL]), MIN_SCAN_INTERVAL
                )
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_SCAN_INTERVAL,
                        default=self._options.get(
                            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                        ),
                    ): int,
                }
            ),
        )
