"""Bosch eBike Flow integration for Home Assistant."""

from __future__ import annotations

import logging
import re
from datetime import timedelta
from typing import Any, Final

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_SCAN_INTERVAL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.config_entry_oauth2_flow import (
    LocalOAuth2Implementation,
    OAuth2Session,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BoschFlowAPIError, BoschFlowOAuthAPI
from .const import (
    AUTH_URL,
    CLIENT_ID,
    CONF_BIKE_ID,
    CONF_BIKE_NAME,
    CONF_BIKE_PASS,
    DEFAULT_SCAN_INTERVAL_MIN,
    DOMAIN,
    KEY_PROFILE,
    KEY_SOC,
    MIN_SCAN_INTERVAL_MIN,
    TOKEN_URL,
)
from .data import normalize_profile

_LOGGER = logging.getLogger(__name__)

PLATFORMS: Final = (Platform.SENSOR, Platform.BINARY_SENSOR)

KEY_COORDINATOR: Final = "coordinator"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Bosch Flow from a config entry."""
    implementation = LocalOAuth2Implementation(
        hass,
        DOMAIN,
        client_id=CLIENT_ID,
        client_secret="not_used",
        authorize_url=AUTH_URL,
        token_url=TOKEN_URL,
    )
    session = OAuth2Session(hass, entry, implementation)
    api = BoschFlowOAuthAPI(session)

    bike_id = entry.data[CONF_BIKE_ID]
    bike_name = entry.data.get(CONF_BIKE_NAME, "eBike")

    coordinator = BoschFlowCoordinator(
        hass=hass,
        api=api,
        entry=entry,
        bike_id=bike_id,
        bike_name=bike_name,
    )
    coordinator.has_flow_plus = await api.get_subscription_active()

    await coordinator.async_refresh()
    if not coordinator.last_update_success:
        raise ConfigEntryNotReady

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        KEY_COORDINATOR: coordinator,
        "_options_snapshot": dict(entry.options),
    }

    entry.async_on_unload(entry.add_update_listener(_async_reload_if_options_changed))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_reload_if_options_changed(
    hass: HomeAssistant, entry: ConfigEntry
) -> None:
    """Reload when options change; ignore data-only updates (e.g. OAuth token refresh)."""
    domain_data = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if not isinstance(domain_data, dict):
        return
    prev = domain_data.get("_options_snapshot")
    current = dict(entry.options)
    if prev == current:
        return
    domain_data["_options_snapshot"] = current
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok


class BoschFlowCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll Bosch cloud for bike profile and optional live state of charge."""

    def __init__(
        self,
        hass: HomeAssistant,
        api: BoschFlowOAuthAPI,
        entry: ConfigEntry,
        bike_id: str,
        bike_name: str,
    ) -> None:
        self.api = api
        self.config_entry = entry
        self.bike_id = bike_id
        self.bike_name = bike_name
        bike_pass = entry.data.get(CONF_BIKE_PASS) or {}
        frame = bike_pass.get("frame") if isinstance(bike_pass, dict) else None
        raw_slug = str(frame or bike_id).lower()
        self.device_slug = re.sub(r"[^a-z0-9]+", "_", raw_slug).strip("_") or "bike"
        self.has_flow_plus = False

        minutes = max(
            int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MIN)),
            MIN_SCAN_INTERVAL_MIN,
        )
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{bike_id}",
            update_interval=timedelta(minutes=minutes),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            profile_raw = await self.api.get_bike_profile(self.bike_id)
            profile = normalize_profile(profile_raw)
            if not profile:
                raise UpdateFailed("Bike profile response was empty or unrecognized")

            soc = None
            if self.has_flow_plus:
                soc = await self.api.get_state_of_charge(self.bike_id)

            return {KEY_PROFILE: profile, KEY_SOC: soc}
        except BoschFlowAPIError as err:
            raise UpdateFailed(f"Bosch API error: {err}") from err
