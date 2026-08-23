"""Data update coordinator for MOVA ViAX."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import MovaViaxAPI, MovaViaxApiError, MovaViaxAuthError, device_display_name
from .const import (
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MODEL_NAMES,
    STATUS_LABELS,
)

_LOGGER = logging.getLogger(__name__)


class MovaViaxCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll one MOVA/Dreame mower on a schedule."""

    def __init__(
        self,
        hass: HomeAssistant,
        api: MovaViaxAPI,
        *,
        device_id: str,
        device_name: str,
        device_model: str,
        update_interval: timedelta | None = None,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            logger=_LOGGER,
            name=f"{DOMAIN}_{device_id}",
            update_interval=update_interval or DEFAULT_SCAN_INTERVAL,
        )
        self.api = api
        self.device_id = str(device_id)
        self.device_name = device_name
        self.device_model = device_model
        self.firmware: str | None = None

    @property
    def model_name(self) -> str:
        """Human-readable model name."""
        return MODEL_NAMES.get(self.device_model, self.device_model or "MOVA ViAX")

    @property
    def device_info(self) -> dict[str, Any]:
        """Home Assistant device registry info."""
        info: dict[str, Any] = {
            "identifiers": {(DOMAIN, self.device_id)},
            "name": self.device_name,
            "manufacturer": "MOVA" if self.device_model.startswith("mova.") else "Dreame",
            "model": self.model_name,
        }
        if self.firmware:
            info["sw_version"] = self.firmware
        return info

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch live mower state from the cloud."""
        try:
            snapshot = await self.api.async_get_device_data(self.device_id)
        except MovaViaxAuthError as err:
            raise UpdateFailed(f"Authentication failed: {err}") from err
        except MovaViaxApiError as err:
            raise UpdateFailed(f"Could not refresh MOVA ViAX: {err}") from err

        if snapshot.get("firmware"):
            self.firmware = snapshot["firmware"]

        status = snapshot.get("status")
        snapshot["status_label"] = STATUS_LABELS.get(status, "unknown" if status is None else str(status))
        snapshot["device_id"] = self.device_id
        snapshot["device_name"] = self.device_name
        snapshot["device_model"] = self.device_model
        return snapshot

    async def async_refresh_device_metadata(self) -> None:
        """Refresh the friendly name if the cloud renamed the mower."""
        try:
            mowers = await self.api.async_get_mowers()
        except (MovaViaxApiError, MovaViaxAuthError) as err:
            _LOGGER.debug("Could not refresh mower metadata: %s", err)
            return
        for mower in mowers:
            if str(mower.get("did")) == self.device_id:
                self.device_name = device_display_name(mower)
                self.device_model = str(mower.get("model") or self.device_model)
                break
