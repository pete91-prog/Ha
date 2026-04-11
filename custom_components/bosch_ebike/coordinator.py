"""Coordinator for Bosch eBike Flow data updates."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BoschEBikeAPI, BoschEBikeAPIError, BoschEBikeAuthError
from .const import (
    ATTR_PROFILE,
    ATTR_SOC,
    CONF_BIKE_ID,
    CONF_BIKE_NAME,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MIN_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


class BoschEBikeDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinate Bosch Flow API polling."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api: BoschEBikeAPI,
        scan_interval_minutes: int,
    ) -> None:
        """Initialize coordinator."""
        self.entry = entry
        self.api = api
        self.bike_id = entry.data[CONF_BIKE_ID]
        self.bike_name = entry.data.get(CONF_BIKE_NAME, "eBike")

        super().__init__(
            hass,
            logger=_LOGGER,
            name=f"{DOMAIN}_{self.bike_id}",
            update_interval=timedelta(
                minutes=max(scan_interval_minutes or DEFAULT_SCAN_INTERVAL, MIN_SCAN_INTERVAL)
            ),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch Bosch bike data."""
        try:
            profile_payload = await self.api.async_get_bike_profile(self.bike_id)
            profile = (profile_payload.get("data") or {}).get("attributes") or {}
            if not profile:
                raise UpdateFailed("Bosch Flow returned an empty bike profile")

            soc = await self.api.async_get_state_of_charge(self.bike_id)
            return {
                ATTR_PROFILE: profile,
                ATTR_SOC: soc,
            }
        except BoschEBikeAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except BoschEBikeAPIError as err:
            raise UpdateFailed(f"Error communicating with Bosch Flow: {err}") from err
