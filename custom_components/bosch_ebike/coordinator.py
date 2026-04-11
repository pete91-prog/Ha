"""Coordinator for Bosch eBike Flow data."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BoschEBikeAPI, BoschEBikeAPIError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class BoschEBikeDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch and merge Bosch bike data."""

    def __init__(
        self,
        hass: HomeAssistant,
        api: BoschEBikeAPI,
        bike_id: str,
        bike_name: str,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            logger=_LOGGER,
            name=f"{DOMAIN}_{bike_id}",
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )
        self.api = api
        self.bike_id = bike_id
        self.bike_name = bike_name

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from Bosch and normalize it for entities."""
        try:
            profile_data = await self.api.get_bike_profile(self.bike_id)
            state_of_charge = await self.api.get_state_of_charge(self.bike_id)
            return self._combine_data(profile_data, state_of_charge)
        except BoschEBikeAPIError as err:
            raise UpdateFailed(f"Error communicating with Bosch API: {err}") from err

    def _combine_data(
        self,
        profile_data: dict[str, Any],
        state_of_charge: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Merge Bosch profile data with live state-of-charge data."""
        try:
            attributes = profile_data["data"]["attributes"]
        except (KeyError, TypeError) as err:
            raise UpdateFailed(f"Unexpected Bosch profile payload: {err}") from err

        batteries: list[dict[str, Any]] = attributes.get("batteries") or []
        battery = batteries[0] if batteries else {}
        drive_unit = attributes.get("driveUnit") or {}
        connected_module = attributes.get("connectedModule") or {}
        remote_control = attributes.get("remoteControl") or {}

        data: dict[str, Any] = {
            "bike": {
                "brand_name": attributes.get("brandName"),
                "frame_number": attributes.get("frameNumber"),
                "total_distance_m": drive_unit.get("totalDistanceTraveled"),
                "is_locked": (drive_unit.get("lock") or {}).get("isLocked"),
                "lock_enabled": (drive_unit.get("lock") or {}).get("isEnabled"),
                "alarm_enabled": connected_module.get("isAlarmFeatureEnabled"),
            },
            "battery": {
                "level_percent": battery.get("batteryLevel"),
                "remaining_wh": battery.get("remainingEnergy"),
                "total_capacity_wh": battery.get("totalEnergy"),
                "is_charging": battery.get("isCharging"),
                "is_charger_connected": battery.get("isChargerConnected"),
                "charge_cycles_total": (
                    battery.get("numberOfFullChargeCycles") or {}
                ).get("total"),
                "delivered_lifetime_wh": battery.get("deliveredWhOverLifetime"),
                "reachable_range_km": None,
                "remaining_energy_rider_wh": None,
                "product_name": battery.get("productName"),
                "software_version": battery.get("softwareVersion"),
                "serial_number": battery.get("serialNumber"),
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

        if not state_of_charge:
            return data

        data["live_data_available"] = True
        data["last_update"] = state_of_charge.get("stateOfChargeLatestUpdate")

        if data["battery"]["level_percent"] is None:
            data["battery"]["level_percent"] = state_of_charge.get("stateOfCharge")
        if data["battery"]["is_charging"] is None:
            data["battery"]["is_charging"] = state_of_charge.get("chargingActive")
        if data["battery"]["is_charger_connected"] is None:
            data["battery"]["is_charger_connected"] = state_of_charge.get(
                "chargerConnected"
            )
        if state_of_charge.get("odometer") is not None:
            data["bike"]["total_distance_m"] = state_of_charge.get("odometer")

        data["battery"]["reachable_range_km"] = state_of_charge.get("reachableRange")
        data["battery"]["remaining_energy_rider_wh"] = state_of_charge.get(
            "remainingEnergyForRider"
        )

        return data
