"""DataUpdateCoordinator for the Bosch eBike Flow integration."""
from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ACCESS_TOKEN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BoschEBikeAPI, BoschEBikeAPIError
from .const import (
    DOMAIN,
    CONF_REFRESH_TOKEN,
    DEFAULT_SCAN_INTERVAL_MIN,
)

_LOGGER = logging.getLogger(__name__)


class BoschEBikeCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch and cache data from the Bosch eBike Flow cloud."""

    def __init__(
        self,
        hass: HomeAssistant,
        api: BoschEBikeAPI,
        bike_id: str,
        bike_name: str,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{bike_id}",
            update_interval=timedelta(minutes=DEFAULT_SCAN_INTERVAL_MIN),
        )
        self.api = api
        self.bike_id = bike_id
        self.bike_name = bike_name
        self._entry = entry

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            profile = await self.api.get_bike_profile(self.bike_id)
            soc = await self.api.get_state_of_charge(self.bike_id)
            combined = self._merge(profile, soc)

            self._persist_tokens()
            return combined

        except BoschEBikeAPIError as err:
            raise UpdateFailed(f"Error communicating with Bosch API: {err}") from err

    # ------------------------------------------------------------------

    def _persist_tokens(self) -> None:
        """Write the latest tokens back to the config entry so they survive restarts."""
        new_data = {**self._entry.data}
        changed = False
        if self.api.access_token and new_data.get(CONF_ACCESS_TOKEN) != self.api.access_token:
            new_data[CONF_ACCESS_TOKEN] = self.api.access_token
            changed = True
        if self.api.refresh_token and new_data.get(CONF_REFRESH_TOKEN) != self.api.refresh_token:
            new_data[CONF_REFRESH_TOKEN] = self.api.refresh_token
            changed = True
        if changed:
            self.hass.config_entries.async_update_entry(self._entry, data=new_data)

    # ------------------------------------------------------------------

    @staticmethod
    def _merge(
        profile: dict[str, Any] | None,
        soc: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Combine bike-profile and state-of-charge responses into a flat structure."""
        attrs = (profile or {}).get("data", {}).get("attributes", {})

        batteries = attrs.get("batteries") or []
        battery = batteries[0] if batteries else {}
        drive_unit = attrs.get("driveUnit") or {}
        connected_module = attrs.get("connectedModule") or {}
        remote_control = attrs.get("remoteControl") or {}

        data: dict[str, Any] = {
            "battery": {
                "level_percent": battery.get("batteryLevel"),
                "remaining_wh": battery.get("remainingEnergy"),
                "total_capacity_wh": battery.get("totalEnergy"),
                "is_charging": battery.get("isCharging"),
                "is_charger_connected": battery.get("isChargerConnected"),
                "charge_cycles_total": (battery.get("numberOfFullChargeCycles") or {}).get("total"),
                "delivered_lifetime_wh": battery.get("deliveredWhOverLifetime"),
                "reachable_range_km": None,
            },
            "bike": {
                "brand": attrs.get("brandName"),
                "total_distance_m": drive_unit.get("totalDistanceTraveled"),
                "is_locked": (drive_unit.get("lock") or {}).get("isLocked"),
                "lock_enabled": (drive_unit.get("lock") or {}).get("isEnabled"),
                "alarm_enabled": connected_module.get("isAlarmFeatureEnabled"),
            },
            "components": {
                "drive_unit": {
                    "product_name": drive_unit.get("productName"),
                    "software_version": drive_unit.get("softwareVersion"),
                    "serial_number": drive_unit.get("serialNumber"),
                },
                "battery": {
                    "product_name": battery.get("productName"),
                    "software_version": battery.get("softwareVersion"),
                    "serial_number": battery.get("serialNumber"),
                },
                "connected_module": {
                    "product_name": connected_module.get("productName"),
                    "software_version": connected_module.get("softwareVersion"),
                    "serial_number": connected_module.get("serialNumber"),
                },
                "remote_control": {
                    "product_name": remote_control.get("productName"),
                    "software_version": remote_control.get("softwareVersion"),
                    "serial_number": remote_control.get("serialNumber"),
                },
            },
            "last_update": None,
            "live_data_available": False,
        }

        if soc:
            data["live_data_available"] = True
            data["last_update"] = soc.get("stateOfChargeLatestUpdate")

            if data["battery"]["level_percent"] is None:
                data["battery"]["level_percent"] = soc.get("stateOfCharge")
            if data["battery"]["is_charging"] is None:
                data["battery"]["is_charging"] = soc.get("chargingActive")
            if data["battery"]["is_charger_connected"] is None:
                data["battery"]["is_charger_connected"] = soc.get("chargerConnected")

            data["battery"]["reachable_range_km"] = soc.get("reachableRange")
            remaining = soc.get("remainingEnergyForRider")
            if remaining is not None:
                data["battery"]["remaining_wh"] = remaining
            if soc.get("odometer") is not None:
                data["bike"]["total_distance_m"] = soc["odometer"]

        return data
