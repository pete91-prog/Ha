"""Typed models for Bosch eBike Flow integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any


@dataclass(slots=True)
class TokenSet:
    """Persisted OAuth token data."""

    access_token: str
    refresh_token: str
    expires_at: datetime | None = None
    refresh_expires_at: datetime | None = None

    @classmethod
    def from_token_response(cls, payload: dict[str, Any], now: datetime) -> "TokenSet":
        """Create token set from OAuth token response payload."""
        expires_at = now + timedelta(seconds=int(payload.get("expires_in", 7200)))
        refresh_expires_in = payload.get("refresh_expires_in")
        refresh_expires_at = (
            now + timedelta(seconds=int(refresh_expires_in))
            if refresh_expires_in is not None and int(refresh_expires_in) > 0
            else None
        )
        return cls(
            access_token=payload["access_token"],
            refresh_token=payload["refresh_token"],
            expires_at=expires_at,
            refresh_expires_at=refresh_expires_at,
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TokenSet":
        """Deserialize TokenSet from storage dict."""
        expires_at = data.get("expires_at")
        refresh_expires_at = data.get("refresh_expires_at")
        return cls(
            access_token=data["access_token"],
            refresh_token=data["refresh_token"],
            expires_at=datetime.fromisoformat(expires_at) if expires_at else None,
            refresh_expires_at=(
                datetime.fromisoformat(refresh_expires_at)
                if refresh_expires_at
                else None
            ),
        )

    def as_dict(self) -> dict[str, Any]:
        """Serialize token data for config entry storage."""
        return {
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "refresh_expires_at": (
                self.refresh_expires_at.isoformat()
                if self.refresh_expires_at
                else None
            ),
        }

    def expires_soon(self, *, now: datetime, margin_seconds: int = 120) -> bool:
        """Return True when token is close to expiry."""
        if self.expires_at is None:
            return False
        return now >= (self.expires_at - timedelta(seconds=margin_seconds))


@dataclass(slots=True)
class CoordinatorData:
    """Data payload returned by the integration coordinator."""

    bike_profile: dict[str, Any]
    state_of_charge: dict[str, Any]
    latest_ride: dict[str, Any]

    @property
    def battery_level(self) -> int | None:
        """Battery level percentage."""
        profile_data = self.bike_profile.get("data", {})
        attrs = profile_data.get("attributes", profile_data)
        batteries = attrs.get("batteries", []) or []
        battery = batteries[0] if batteries else {}
        return self.state_of_charge.get("stateOfCharge", battery.get("batteryLevel"))

    @property
    def charging_active(self) -> bool | None:
        """Charging active state."""
        profile_data = self.bike_profile.get("data", {})
        attrs = profile_data.get("attributes", profile_data)
        batteries = attrs.get("batteries", []) or []
        battery = batteries[0] if batteries else {}
        return self.state_of_charge.get("chargingActive", battery.get("isCharging"))

    @property
    def charger_connected(self) -> bool | None:
        """Whether charger is connected."""
        profile_data = self.bike_profile.get("data", {})
        attrs = profile_data.get("attributes", profile_data)
        batteries = attrs.get("batteries", []) or []
        battery = batteries[0] if batteries else {}
        return self.state_of_charge.get(
            "chargerConnected", battery.get("isChargerConnected")
        )

    @property
    def remaining_energy_wh(self) -> float | None:
        """Remaining energy in Wh."""
        profile_data = self.bike_profile.get("data", {})
        attrs = profile_data.get("attributes", profile_data)
        batteries = attrs.get("batteries", []) or []
        battery = batteries[0] if batteries else {}
        value = self.state_of_charge.get(
            "remainingEnergyForRider", battery.get("remainingEnergy")
        )
        return float(value) if value is not None else None

    @property
    def odometer_km(self) -> float | None:
        """Odometer in kilometers."""
        profile_data = self.bike_profile.get("data", {})
        attrs = profile_data.get("attributes", profile_data)
        drive_unit = attrs.get("driveUnit", {}) or {}
        value = self.state_of_charge.get("odometer")
        if value is None:
            value = drive_unit.get("totalDistanceTraveled")
        return float(value) if value is not None else None

    def _range_by_mode(self, mode: str) -> float | None:
        for item in self.state_of_charge.get("reachableRange", []) or []:
            if str(item.get("assistanceMode", "")).lower() == mode:
                distance = item.get("distance")
                return float(distance) if distance is not None else None
        return None

    @property
    def reachable_range_eco_km(self) -> float | None:
        return self._range_by_mode("eco")

    @property
    def reachable_range_tour_km(self) -> float | None:
        return self._range_by_mode("tour")

    @property
    def reachable_range_sport_km(self) -> float | None:
        return self._range_by_mode("sport")

    @property
    def reachable_range_turbo_km(self) -> float | None:
        return self._range_by_mode("turbo")

    @property
    def state_of_charge_timestamp(self) -> datetime | None:
        timestamp = self.state_of_charge.get("stateOfChargeLatestUpdate")
        if not timestamp:
            return None
        try:
            return datetime.fromisoformat(str(timestamp).replace("Z", "+00:00"))
        except ValueError:
            return None

    @property
    def last_ride_distance_km(self) -> float | None:
        attrs = self.latest_ride.get("attributes", {})
        distance_m = attrs.get("distance")
        return float(distance_m) / 1000 if distance_m is not None else None

    @property
    def last_ride_started_at(self) -> datetime | None:
        attrs = self.latest_ride.get("attributes", {})
        started_at = attrs.get("startTime")
        if not started_at:
            return None
        try:
            return datetime.fromisoformat(str(started_at).replace("Z", "+00:00"))
        except ValueError:
            return None

    @property
    def last_ride_duration_s(self) -> int | None:
        attrs = self.latest_ride.get("attributes", {})
        duration = attrs.get("duration")
        return int(duration) if duration is not None else None
