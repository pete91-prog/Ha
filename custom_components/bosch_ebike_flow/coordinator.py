"""Data update coordinator for Bosch eBike Flow."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BoschFlowApiClient, BoschFlowApiError
from .const import (
    CONF_BIKE_ID,
    CONF_BIKE_NAME,
    CONF_SCAN_INTERVAL_MINUTES,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
    MIN_SCAN_INTERVAL_MINUTES,
)
from .models import CoordinatorData

_LOGGER = logging.getLogger(__name__)


class BoschFlowDataCoordinator(DataUpdateCoordinator[CoordinatorData]):
    """Coordinate Bosch Flow cloud polling."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api_client: BoschFlowApiClient,
    ) -> None:
        scan_interval = int(
            entry.options.get(CONF_SCAN_INTERVAL_MINUTES, DEFAULT_SCAN_INTERVAL_MINUTES)
        )
        scan_interval = max(scan_interval, MIN_SCAN_INTERVAL_MINUTES)

        super().__init__(
            hass,
            logger=_LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(minutes=scan_interval),
        )
        self.entry = entry
        self.api = api_client
        self.bike_id = str(entry.data[CONF_BIKE_ID])
        self.bike_name = str(entry.data[CONF_BIKE_NAME])

    async def _async_update_data(self) -> CoordinatorData:
        try:
            profile = await self.api.get_bike_profile(self.bike_id)
            soc = await self.api.get_state_of_charge(self.bike_id)
            latest_ride = await self.api.get_latest_ride(self.bike_id)
        except BoschFlowApiError as err:
            raise UpdateFailed(f"Bosch Flow update failed: {err}") from err

        return CoordinatorData(
            bike_profile=profile,
            state_of_charge=soc or {},
            latest_ride=latest_ride or {},
        )
