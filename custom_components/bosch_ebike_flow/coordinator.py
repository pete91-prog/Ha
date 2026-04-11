"""DataUpdateCoordinator for Bosch eBike Flow integration."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ACCESS_TOKEN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BoschEBikeFlowAPI, BoschEBikeFlowAuthError, BoschEBikeFlowError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class BoschEBikeFlowCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinate periodic data fetches from the Bosch eBike Flow cloud API."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        api: BoschEBikeFlowAPI,
        bike_id: str,
        bike_name: str,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{bike_id}",
            update_interval=timedelta(minutes=DEFAULT_SCAN_INTERVAL),
        )
        self.api = api
        self.bike_id = bike_id
        self.bike_name = bike_name

    # ------------------------------------------------------------------
    # Data fetch
    # ------------------------------------------------------------------

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            profile = await self.api.get_bike_profile(self.bike_id)
            if not profile:
                raise UpdateFailed(f"Bike profile not found for ID {self.bike_id}")

            soc = None
            try:
                soc = await self.api.get_state_of_charge(self.bike_id)
            except BoschEBikeFlowError:
                _LOGGER.debug("Live state-of-charge unavailable (bike offline?)")

            combined = self._parse(profile, soc)
            _LOGGER.debug(
                "Updated bike %s: battery=%s%% charging=%s",
                self.bike_id,
                combined.get("battery", {}).get("level_percent"),
                combined.get("battery", {}).get("is_charging"),
            )
            return combined

        except BoschEBikeFlowAuthError as err:
            raise UpdateFailed(f"Authentication error: {err}") from err
        except BoschEBikeFlowError as err:
            raise UpdateFailed(f"API error: {err}") from err

    # ------------------------------------------------------------------
    # Data parsing / normalisation
    # ------------------------------------------------------------------

    def _parse(
        self,
        profile: dict[str, Any],
        soc: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Merge bike-profile and state-of-charge into a unified dict."""
        attrs = profile.get("data", {}).get("attributes", {}) or {}
        batteries: list[dict] = attrs.get("batteries") or []
        batt: dict = batteries[0] if batteries else {}
        drive_unit: dict = attrs.get("driveUnit") or {}
        conn_mod: dict = attrs.get("connectedModule") or {}
        remote: dict = attrs.get("remoteControl") or {}

        data: dict[str, Any] = {
            "battery": {
                "level_percent": batt.get("batteryLevel"),
                "remaining_wh": batt.get("remainingEnergy"),
                "total_capacity_wh": batt.get("totalEnergy"),
                "is_charging": batt.get("isCharging"),
                "is_charger_connected": batt.get("isChargerConnected"),
                "charge_cycles_total": (batt.get("numberOfFullChargeCycles") or {}).get("total"),
                "charge_cycles_partial": (batt.get("numberOfFullChargeCycles") or {}).get("partial"),
                "delivered_lifetime_wh": batt.get("deliveredWhOverLifetime"),
                "product_name": batt.get("productName"),
                "software_version": batt.get("softwareVersion"),
                "serial_number": batt.get("serialNumber"),
                # live fields filled in below
                "reachable_range_km": None,
                "remaining_energy_rider_wh": None,
            },
            "bike": {
                "total_distance_m": drive_unit.get("totalDistanceTraveled"),
                "is_locked": (drive_unit.get("lock") or {}).get("isLocked"),
                "lock_enabled": (drive_unit.get("lock") or {}).get("isEnabled"),
                "alarm_enabled": conn_mod.get("isAlarmFeatureEnabled"),
            },
            "components": {
                "drive_unit": {
                    "product_name": drive_unit.get("productName"),
                    "software_version": drive_unit.get("softwareVersion"),
                    "serial_number": drive_unit.get("serialNumber"),
                },
                "battery": {
                    "product_name": batt.get("productName"),
                    "software_version": batt.get("softwareVersion"),
                    "serial_number": batt.get("serialNumber"),
                },
                "connected_module": {
                    "product_name": conn_mod.get("productName"),
                    "software_version": conn_mod.get("softwareVersion"),
                    "serial_number": conn_mod.get("serialNumber"),
                },
                "remote_control": {
                    "product_name": remote.get("productName"),
                    "software_version": remote.get("softwareVersion"),
                    "serial_number": remote.get("serialNumber"),
                },
            },
            "meta": {
                "brand": attrs.get("brandName"),
                "live_data_available": False,
                "last_update": None,
            },
        }

        if soc:
            b = data["battery"]
            data["meta"]["live_data_available"] = True
            data["meta"]["last_update"] = soc.get("stateOfChargeLatestUpdate")

            # Prefer live values; fall back to profile values when live is None
            b["level_percent"] = _coalesce(soc.get("stateOfCharge"), b["level_percent"])
            b["is_charging"] = _coalesce(soc.get("chargingActive"), b["is_charging"])
            b["is_charger_connected"] = _coalesce(soc.get("chargerConnected"), b["is_charger_connected"])
            b["remaining_energy_rider_wh"] = soc.get("remainingEnergyForRider")
            b["reachable_range_km"] = soc.get("reachableRange")

            # Live odometer is more accurate
            if soc.get("odometer") is not None:
                data["bike"]["total_distance_m"] = soc["odometer"]

        return data


def _coalesce(primary: Any, fallback: Any) -> Any:
    return primary if primary is not None else fallback
