"""DataUpdateCoordinator for Bosch eBike Flow."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BoschFlowApiClient, BoschFlowApiError
from .const import CONF_BIKE_ID, CONF_BIKE_NAME, DEFAULT_UPDATE_INTERVAL_MINUTES, DOMAIN
from .model import combine_bike_data

_LOGGER = logging.getLogger(__name__)


class BoschFlowCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinate Bosch Flow updates for a single bike."""

    def __init__(
        self,
        hass,
        entry: ConfigEntry,
        api: BoschFlowApiClient,
    ) -> None:
        """Initialize the coordinator."""
        self.entry = entry
        self.api = api
        self.bike_id = entry.data[CONF_BIKE_ID]
        self.bike_name = entry.data.get(CONF_BIKE_NAME, "eBike")

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{self.bike_id}",
            update_interval=timedelta(minutes=DEFAULT_UPDATE_INTERVAL_MINUTES),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch and normalize Bosch bike data."""
        try:
            profile_data = await self.api.get_bike_profile(self.bike_id)
            if not profile_data:
                raise UpdateFailed("Bosch did not return a bike profile")

            soc_data = None
            try:
                soc_data = await self.api.get_state_of_charge(self.bike_id)
            except BoschFlowApiError as err:
                # The profile endpoint is enough to keep the integration working.
                _LOGGER.debug("Live Bosch state-of-charge unavailable for %s: %s", self.bike_id, err)

            return combine_bike_data(profile_data, soc_data)
        except UpdateFailed:
            raise
        except BoschFlowApiError as err:
            raise UpdateFailed(f"Error communicating with Bosch API: {err}") from err
