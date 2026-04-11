"""Data coordinator for Bosch Flow integration."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BoschFlowAPI, BoschFlowApiError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

LOGGER = logging.getLogger(__name__)


class BoschFlowDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch and merge Bosch bike data on a schedule."""

    def __init__(
        self,
        hass: HomeAssistant,
        api: BoschFlowAPI,
        bike_id: str,
        bike_name: str,
    ) -> None:
        """Initialize coordinator."""
        super().__init__(
            hass,
            logger=LOGGER,
            name=f"{DOMAIN}_{bike_id}",
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self.api = api
        self.bike_id = bike_id
        self.bike_name = bike_name
        self.model_name = "Bosch eBike"
        self.device_info: dict[str, Any] = {
            "identifiers": {(DOMAIN, bike_id)},
            "name": bike_name,
            "manufacturer": "Bosch",
            "model": self.model_name,
        }

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch profile and live state-of-charge data."""
        try:
            profile_data = await self.api.get_bike_profile(self.bike_id)
            if not profile_data:
                raise UpdateFailed("No bike profile returned from Bosch Flow API")

            state_of_charge = await self.api.get_state_of_charge(self.bike_id)
            return self._combine_data(profile_data, state_of_charge)
        except BoschFlowApiError as err:
            raise UpdateFailed(f"Error communicating with Bosch Flow API: {err}") from err

    def _combine_data(
        self,
        profile_data: dict[str, Any],
        state_of_charge: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Merge profile and live charge data into one structure."""
        attributes = profile_data.get("data", {}).get("attributes", {})
        batteries = attributes.get("batteries") or []
        battery = batteries[0] if batteries else {}
        drive_unit = attributes.get("driveUnit") or {}
        connected_module = attributes.get("connectedModule") or {}
        remote_control = attributes.get("remoteControl") or {}

        if drive_unit.get("productName"):
            self.model_name = drive_unit["productName"]
            self.device_info["model"] = self.model_name

        if drive_unit.get("serialNumber"):
            self.device_info["serial_number"] = drive_unit["serialNumber"]

        combined: dict[str, Any] = {
            "bike": {
                "brand": attributes.get("brandName"),
                "model": drive_unit.get("productName"),
                "total_distance_m": drive_unit.get("totalDistanceTraveled"),
                "is_locked": (drive_unit.get("lock") or {}).get("isLocked"),
                "alarm_enabled": connected_module.get("isAlarmFeatureEnabled"),
            },
            "battery": {
                "level_percent": battery.get("batteryLevel"),
                "remaining_wh": battery.get("remainingEnergy"),
                "total_capacity_wh": battery.get("totalEnergy"),
                "is_charging": battery.get("isCharging"),
                "is_charger_connected": battery.get("isChargerConnected"),
                "charge_cycles_total": (battery.get("numberOfFullChargeCycles") or {}).get(
                    "total"
                ),
                "delivered_lifetime_wh": battery.get("deliveredWhOverLifetime"),
                "reachable_range_km": None,
                "last_update": None,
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
            "has_live_data": False,
        }

        if state_of_charge:
            combined["has_live_data"] = True
            combined["battery"]["last_update"] = state_of_charge.get("stateOfChargeLatestUpdate")
            combined["battery"]["level_percent"] = state_of_charge.get(
                "stateOfCharge",
                combined["battery"]["level_percent"],
            )
            combined["battery"]["is_charging"] = state_of_charge.get(
                "chargingActive",
                combined["battery"]["is_charging"],
            )
            combined["battery"]["is_charger_connected"] = state_of_charge.get(
                "chargerConnected",
                combined["battery"]["is_charger_connected"],
            )
            combined["battery"]["remaining_wh"] = state_of_charge.get(
                "remainingEnergyForRider",
                combined["battery"]["remaining_wh"],
            )

            reachable_range = state_of_charge.get("reachableRange")
            if isinstance(reachable_range, list) and reachable_range:
                combined["battery"]["reachable_range_km"] = reachable_range

            odometer = state_of_charge.get("odometer")
            if odometer is not None:
                combined["bike"]["total_distance_m"] = odometer

        return combined
