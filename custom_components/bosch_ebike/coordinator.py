"""Data update coordinator for Bosch eBike Flow integration."""
import logging
import time
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BoschEBikeAPI, BoschEBikeAPIError
from .const import (
    DOMAIN,
    CONF_BIKE_ID,
    CONF_BIKE_NAME,
    CONF_TOKEN,
    CONF_REFRESH_TOKEN,
    CONF_EXPIRES_AT,
    DEFAULT_SCAN_INTERVAL,
    KEY_PROFILE,
    KEY_SOC,
)

_LOGGER = logging.getLogger(__name__)


class BoschEBikeDataUpdateCoordinator(DataUpdateCoordinator):
    """Coordinator to manage fetching Bosch eBike data from the API."""

    def __init__(self, hass: HomeAssistant, config_entry: ConfigEntry) -> None:
        self.config_entry = config_entry
        self.bike_id: str = config_entry.data[CONF_BIKE_ID]
        self.bike_name: str = config_entry.data.get(CONF_BIKE_NAME, "eBike")
        self.has_subscription = False

        session = async_get_clientsession(hass)
        self.api = BoschEBikeAPI(session)

        token_data = config_entry.data.get(CONF_TOKEN, {})
        self.api.set_tokens(
            access_token=token_data.get(CONF_ACCESS_TOKEN, ""),
            refresh_token=token_data.get(CONF_REFRESH_TOKEN, ""),
            expires_at=token_data.get(CONF_EXPIRES_AT, 0),
        )

        scan_interval = timedelta(
            minutes=max(
                config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                1,
            )
        )

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{self.bike_id}",
            update_interval=scan_interval,
        )

    async def async_init(self) -> None:
        """Run post-init tasks like checking subscription status."""
        self.has_subscription = await self.api.get_subscription_status()
        _LOGGER.debug(
            "Subscription status for %s: %s", self.bike_id, self.has_subscription
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from Bosch eBike API."""
        try:
            profile_data = await self.api.get_bike_profile(self.bike_id)

            soc_data = None
            if self.has_subscription:
                try:
                    soc_data = await self.api.get_state_of_charge(self.bike_id)
                except Exception:
                    _LOGGER.debug(
                        "Live state-of-charge not available (bike offline?)"
                    )

            new_data = {KEY_PROFILE: profile_data, KEY_SOC: soc_data}

            await self._persist_refreshed_tokens()

            return new_data

        except BoschEBikeAPIError as err:
            raise UpdateFailed(
                f"Error communicating with Bosch API: {err}"
            ) from err

    async def _persist_refreshed_tokens(self) -> None:
        """Persist refreshed tokens back to the config entry."""
        if not self.api.access_token:
            return

        current_token = self.config_entry.data.get(CONF_TOKEN, {})
        new_token = {
            CONF_ACCESS_TOKEN: self.api.access_token,
            CONF_REFRESH_TOKEN: self.api.refresh_token or current_token.get(CONF_REFRESH_TOKEN, ""),
            CONF_EXPIRES_AT: (
                self.api.token_expires_at.timestamp()
                if self.api.token_expires_at
                else time.time() + 7200
            ),
        }

        if new_token.get(CONF_ACCESS_TOKEN) != current_token.get(CONF_ACCESS_TOKEN):
            self.hass.config_entries.async_update_entry(
                self.config_entry,
                data={**self.config_entry.data, CONF_TOKEN: new_token},
            )
