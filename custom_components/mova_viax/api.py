"""MOVAhome / Dreamehome cloud client for ViAX and related mowers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
import random
from typing import Any
from urllib.parse import urlencode

import aiohttp
import async_timeout
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.padding import PKCS7

from .const import (
    AIID_DOCK,
    AIID_PAUSE,
    AIID_START,
    AIID_STOP,
    APP_META,
    APP_USER_AGENT,
    BRAND_MOVA,
    HOSTS,
    IOT_PREFIX_DREAME,
    IOT_PREFIX_MOVA,
    MODEL_NAMES,
    OAUTH_BASIC_AUTH,
    PASSWORD_SALT,
    PIID_BATTERY,
    PIID_CHARGING,
    PIID_DEVICE_CODE,
    PIID_FIRMWARE,
    PIID_STATUS,
    REGIONS,
    RLC_AES_KEY,
    SIID_ACTION,
    SIID_BATTERY,
    SIID_DEVICE,
    SIID_STATUS,
    TENANT_DREAME,
    TENANT_MOVA,
)

_LOGGER = logging.getLogger(__name__)

CLOUD_PORT = 13267
REQUEST_TIMEOUT = 20


class MovaViaxError(Exception):
    """Base exception for MOVA ViAX cloud failures."""


class MovaViaxAuthError(MovaViaxError):
    """Authentication or token errors."""


class MovaViaxApiError(MovaViaxError):
    """API request errors."""


def hash_password(password: str) -> str:
    """Return the salted MD5 digest used by MOVAhome / Dreamehome."""
    return hashlib.md5(f"{password}{PASSWORD_SALT}".encode()).hexdigest()


def build_rlc_header(region: str, lang: str, country: str) -> str:
    """Build the dreame-rlc header: AES-128-ECB of region|lang|country."""
    plaintext = f"{region}|{lang}|{country}".encode()
    padder = PKCS7(128).padder()
    padded = padder.update(plaintext) + padder.finalize()
    cipher = Cipher(algorithms.AES(RLC_AES_KEY.encode()), modes.ECB())
    encryptor = cipher.encryptor()
    return (encryptor.update(padded) + encryptor.finalize()).hex()


def cloud_host(brand: str, region: str) -> str:
    """Return the cloud hostname for a brand/region pair."""
    try:
        return HOSTS[(brand, region)]
    except KeyError as err:
        raise MovaViaxApiError(f"Unsupported brand/region: {brand}/{region}") from err


def tenant_id_for_brand(brand: str) -> str:
    """Return the cloud tenant id for a brand."""
    return TENANT_MOVA if brand == BRAND_MOVA else TENANT_DREAME


def iot_prefix_for_brand(brand: str) -> str:
    """Return the sendCommand path prefix for a brand."""
    return IOT_PREFIX_MOVA if brand == BRAND_MOVA else IOT_PREFIX_DREAME


def is_mower(device: dict[str, Any]) -> bool:
    """Return True if the bound device looks like a robotic mower."""
    model = str(device.get("model") or "").lower()
    return ".mower." in model or model.startswith("mova.mower") or model.startswith("dreame.mower")


def device_display_name(device: dict[str, Any]) -> str:
    """Build a friendly name from cloud device metadata."""
    custom = (device.get("customName") or "").strip()
    if custom:
        return custom
    model = str(device.get("model") or "")
    if model in MODEL_NAMES:
        return MODEL_NAMES[model]
    if model:
        return model
    return f"MOVA mower {device.get('did', '')}"


def _as_int(value: Any) -> int | None:
    """Best-effort int conversion."""
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _first_present(*values: Any) -> Any:
    """Return the first value that is not None."""
    for value in values:
        if value is not None:
            return value
    return None


def parse_device_snapshot(payload: Any, device_id: str) -> dict[str, Any]:
    """Normalize getDeviceData / get_properties payloads into one snapshot.

    MOVA ViAX units often put the numeric device id in each property's ``did``
    field instead of a property id. The siid/piid pair is still valid, so the
    parser keys off those and ignores a non-property ``did``.
    """
    snapshot: dict[str, Any] = {
        "status": None,
        "status_label": None,
        "battery": None,
        "charging": None,
        "device_code": None,
        "firmware": None,
        "raw": payload,
    }

    records = _extract_property_records(payload, device_id)
    settings = _extract_settings_blob(payload)

    snapshot["status"] = _as_int(
        _first_present(records.get((SIID_STATUS, PIID_STATUS)), settings.get("workStatus"))
    )
    snapshot["battery"] = _as_int(
        _first_present(
            records.get((SIID_BATTERY, PIID_BATTERY)),
            settings.get("batteryLevel"),
            settings.get("battery"),
        )
    )
    charging = _first_present(
        records.get((SIID_BATTERY, PIID_CHARGING)),
        settings.get("chargingState"),
        settings.get("charging"),
    )
    if isinstance(charging, bool):
        snapshot["charging"] = charging
    else:
        charging_code = _as_int(charging)
        snapshot["charging"] = None if charging_code is None else charging_code == 1

    snapshot["device_code"] = _as_int(
        _first_present(records.get((SIID_STATUS, PIID_DEVICE_CODE)), settings.get("deviceCode"))
    )
    snapshot["firmware"] = _first_present(
        records.get((SIID_DEVICE, PIID_FIRMWARE)), settings.get("firmware"), settings.get("fwVer")
    )
    if snapshot["firmware"] is not None:
        snapshot["firmware"] = str(snapshot["firmware"])

    return snapshot


def _extract_property_records(payload: Any, device_id: str) -> dict[tuple[int, int], Any]:
    """Collect siid/piid values from list or dict cloud payloads."""
    records: dict[tuple[int, int], Any] = {}
    for item in _iter_property_items(payload):
        siid = _as_int(item.get("siid"))
        piid = _as_int(item.get("piid"))
        if siid is None or piid is None:
            continue
        if "value" in item:
            records[(siid, piid)] = item.get("value")
            continue
        # Some firmwares reuse "did" for the device id; prefer siid/piid.
        did_value = item.get("did")
        if did_value is not None and str(did_value) != str(device_id):
            records[(siid, piid)] = did_value
    return records


def _iter_property_items(payload: Any) -> list[dict[str, Any]]:
    """Walk common Dreame/MOVA property container shapes."""
    if payload is None:
        return []
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if not isinstance(payload, dict):
        return []

    for key in ("data", "result", "model"):
        nested = payload.get(key)
        if isinstance(nested, list):
            return [item for item in nested if isinstance(item, dict)]
        if isinstance(nested, dict):
            inner = nested.get("model") or nested.get("data") or nested.get("result")
            if isinstance(inner, list):
                return [item for item in inner if isinstance(item, dict)]

    items: list[dict[str, Any]] = []
    for value in payload.values():
        if isinstance(value, list):
            items.extend(item for item in value if isinstance(item, dict) and "siid" in item)
    return items


def _extract_settings_blob(payload: Any) -> dict[str, Any]:
    """Parse v2 SETTINGS.0 JSON when the cloud ignores siid/piid filters."""
    if not isinstance(payload, dict):
        return {}
    containers = [payload]
    data = payload.get("data")
    if isinstance(data, dict):
        containers.append(data)
        if isinstance(data.get("data"), dict):
            containers.append(data["data"])

    for container in containers:
        raw = container.get("SETTINGS.0") or container.get("SETTINGS")
        if isinstance(raw, dict):
            return raw
        if isinstance(raw, str):
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                return parsed
    return {}


class MovaViaxAPI:
    """Async client for MOVAhome / Dreamehome mower cloud APIs."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        *,
        username: str,
        password: str,
        brand: str,
        region: str,
        country: str | None = None,
        access_token: str | None = None,
        refresh_token: str | None = None,
        uid: str | None = None,
        tenant_id: str | None = None,
    ) -> None:
        """Initialize the cloud client."""
        self._session = session
        self.username = username
        self.password = password
        self.brand = brand
        self.region = region
        region_defaults = REGIONS.get(region, {"country": "DE", "lang": "en"})
        self.country = country or region_defaults["country"]
        self.lang = region_defaults["lang"]
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.uid = uid
        self.tenant_id = tenant_id or tenant_id_for_brand(brand)
        self._token_expires_at: datetime | None = None

    @property
    def host(self) -> str:
        """Cloud hostname."""
        return cloud_host(self.brand, self.region)

    def _base_url(self) -> str:
        return f"https://{self.host}:{CLOUD_PORT}"

    def _headers(self, *, authenticated: bool, json_body: bool) -> dict[str, str]:
        auth = f"bearer {self.access_token}" if authenticated and self.access_token else "bearer"
        return {
            "user-agent": APP_USER_AGENT,
            "authorization": OAUTH_BASIC_AUTH,
            "content-type": "application/json" if json_body else "application/x-www-form-urlencoded",
            "dreame-auth": auth,
            "dreame-meta": APP_META,
            "dreame-rlc": build_rlc_header(self.region, self.lang, self.country),
            "tenant-id": self.tenant_id,
        }

    def _set_token_data(self, token_data: dict[str, Any]) -> None:
        self.access_token = token_data["access_token"]
        self.refresh_token = token_data.get("refresh_token", self.refresh_token)
        self.uid = str(token_data.get("uid") or self.uid or "")
        if token_data.get("tenant_id"):
            self.tenant_id = str(token_data["tenant_id"])
        expires_in = token_data.get("expires_in", 7200)
        self._token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=int(expires_in))

    async def async_login(self) -> dict[str, Any]:
        """Authenticate with username and password."""
        body = urlencode(
            {
                "grant_type": "password",
                "scope": "all",
                "platform": "IOS",
                "type": "account",
                "username": self.username,
                "password": hash_password(self.password),
                "country": self.country,
                "lang": self.lang,
            }
        )
        return await self._async_token_request(body)

    async def async_refresh_token(self) -> dict[str, Any]:
        """Refresh the access token, falling back to a full login."""
        if not self.refresh_token:
            return await self.async_login()
        body = urlencode(
            {
                "grant_type": "refresh_token",
                "refresh_token": self.refresh_token,
            }
        )
        try:
            return await self._async_token_request(body)
        except MovaViaxAuthError:
            _LOGGER.info("Refresh token rejected, signing in again")
            return await self.async_login()

    async def _async_token_request(self, body: str) -> dict[str, Any]:
        url = f"{self._base_url()}/dreame-auth/oauth/token"
        try:
            async with async_timeout.timeout(REQUEST_TIMEOUT):
                async with self._session.post(
                    url, data=body, headers=self._headers(authenticated=False, json_body=False)
                ) as response:
                    payload = await _read_json(response)
                    if response.status != 200 or payload.get("error"):
                        raise MovaViaxAuthError(
                            payload.get("error_description")
                            or payload.get("error")
                            or f"Login failed ({response.status})"
                        )
                    if not payload.get("access_token"):
                        raise MovaViaxAuthError("Login response did not include an access token")
                    self._set_token_data(payload)
                    return payload
        except aiohttp.ClientError as err:
            raise MovaViaxAuthError(f"Login request failed: {err}") from err

    async def _async_ensure_token(self) -> None:
        if not self.access_token:
            await self.async_login()
            return
        if self._token_expires_at is None:
            return
        if self._token_expires_at - datetime.now(timezone.utc) < timedelta(minutes=2):
            await self.async_refresh_token()

    async def _async_json_request(
        self, path: str, payload: dict[str, Any], *, retry: bool = True
    ) -> dict[str, Any]:
        await self._async_ensure_token()
        url = f"{self._base_url()}{path}"
        try:
            async with async_timeout.timeout(REQUEST_TIMEOUT):
                async with self._session.post(
                    url,
                    json=payload,
                    headers=self._headers(authenticated=True, json_body=True),
                ) as response:
                    if response.status == 401 and retry:
                        await self.async_refresh_token()
                        return await self._async_json_request(path, payload, retry=False)
                    data = await _read_json(response)
                    if response.status >= 400:
                        raise MovaViaxApiError(f"HTTP {response.status} for {path}: {data}")
                    if data.get("code") not in (None, 0, "0"):
                        raise MovaViaxApiError(
                            data.get("msg") or data.get("message") or f"Cloud error for {path}: {data}"
                        )
                    return data
        except aiohttp.ClientError as err:
            raise MovaViaxApiError(f"Request to {path} failed: {err}") from err

    async def async_get_devices(self) -> list[dict[str, Any]]:
        """Return devices bound to the MOVAhome / Dreamehome account."""
        payload = {
            "sharedStatus": 1,
            "current": 1,
            "size": 100,
            "lang": self.lang,
            "timestamp": int(datetime.now(timezone.utc).timestamp() * 1000),
        }
        response = await self._async_json_request(
            "/dreame-user-iot/iotuserbind/device/listV2", payload
        )
        return _extract_device_list(response)

    async def async_get_mowers(self) -> list[dict[str, Any]]:
        """Return mower devices only."""
        return [device for device in await self.async_get_devices() if is_mower(device)]

    async def async_get_device_data(self, device_id: str) -> dict[str, Any]:
        """Read live properties for one mower."""
        payload = {
            "did": str(device_id),
            "model": [
                {"siid": SIID_STATUS, "piid": PIID_STATUS},
                {"siid": SIID_STATUS, "piid": PIID_DEVICE_CODE},
                {"siid": SIID_BATTERY, "piid": PIID_BATTERY},
                {"siid": SIID_BATTERY, "piid": PIID_CHARGING},
                {"siid": SIID_DEVICE, "piid": PIID_FIRMWARE},
            ],
        }
        try:
            response = await self._async_json_request(
                "/dreame-user-iot/iotuserdata/getDeviceData", payload
            )
            return parse_device_snapshot(response, str(device_id))
        except MovaViaxApiError as err:
            _LOGGER.debug("getDeviceData failed, falling back to get_properties: %s", err)
            response = await self.async_send_command(
                device_id,
                method="get_properties",
                params=[
                    {"did": str(device_id), "siid": SIID_STATUS, "piid": PIID_STATUS},
                    {"did": str(device_id), "siid": SIID_STATUS, "piid": PIID_DEVICE_CODE},
                    {"did": str(device_id), "siid": SIID_BATTERY, "piid": PIID_BATTERY},
                    {"did": str(device_id), "siid": SIID_BATTERY, "piid": PIID_CHARGING},
                    {"did": str(device_id), "siid": SIID_DEVICE, "piid": PIID_FIRMWARE},
                ],
            )
            return parse_device_snapshot(response, str(device_id))

    async def async_send_command(
        self,
        device_id: str,
        *,
        method: str,
        params: Any,
    ) -> dict[str, Any]:
        """Send a MiOT command envelope to the device."""
        request_id = random.randint(1000, 9999)
        envelope = {
            "did": str(device_id),
            "id": request_id,
            "data": {
                "did": str(device_id),
                "id": request_id,
                "method": method,
                "params": params,
                "from": "ha_mova_viax",
            },
        }
        prefix = iot_prefix_for_brand(self.brand)
        return await self._async_json_request(f"/dreame-iot-com-{prefix}/device/sendCommand", envelope)

    async def async_send_action(self, device_id: str, siid: int, aiid: int) -> dict[str, Any]:
        """Execute a MiOT action such as start, pause, or dock."""
        return await self.async_send_command(
            device_id,
            method="action",
            params={"did": str(device_id), "siid": siid, "aiid": aiid, "in": []},
        )

    async def async_start(self, device_id: str) -> dict[str, Any]:
        """Start mowing using the active mower mode."""
        return await self.async_send_action(device_id, SIID_ACTION, AIID_START)

    async def async_pause(self, device_id: str) -> dict[str, Any]:
        """Pause the current mowing job."""
        return await self.async_send_action(device_id, SIID_ACTION, AIID_PAUSE)

    async def async_dock(self, device_id: str) -> dict[str, Any]:
        """Send the mower back to its dock."""
        return await self.async_send_action(device_id, SIID_ACTION, AIID_DOCK)

    async def async_stop(self, device_id: str) -> dict[str, Any]:
        """Stop mowing and leave the mower in place."""
        return await self.async_send_action(device_id, SIID_ACTION, AIID_STOP)


def _extract_device_list(response: dict[str, Any]) -> list[dict[str, Any]]:
    """Pull the device array out of listV2 response wrappers."""
    data = response.get("data", response)
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict):
        for key in ("page", "list", "devices", "records"):
            items = data.get(key)
            if isinstance(items, list):
                return [item for item in items if isinstance(item, dict)]
    return []


async def _read_json(response: aiohttp.ClientResponse) -> dict[str, Any]:
    """Read a JSON object, raising a clear error for non-JSON bodies."""
    try:
        payload = await response.json(content_type=None)
    except aiohttp.ContentTypeError as err:
        text = await response.text()
        raise MovaViaxApiError(f"Non-JSON response ({response.status}): {text[:200]}") from err
    if isinstance(payload, dict):
        return payload
    raise MovaViaxApiError(f"Unexpected JSON payload: {payload!r}")
