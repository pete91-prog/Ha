"""HTTP client for Bosch Connected Biking (eBike Flow) cloud APIs."""

from __future__ import annotations

import base64
import hashlib
import logging
import secrets
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import urlencode

import aiohttp
import async_timeout

from homeassistant.helpers.config_entry_oauth2_flow import OAuth2Session

from .const import (
    AUTH_URL,
    BIKEPASS_API_BASE_URL,
    BIKEPASS_ENDPOINT_PASSES,
    CLIENT_ID,
    IN_APP_PURCHASE_API_BASE_URL,
    IN_APP_PURCHASE_ENDPOINT_STATE,
    PROFILE_API_BASE_URL,
    PROFILE_ENDPOINT_BIKE_PROFILE,
    PROFILE_ENDPOINT_BIKE_PROFILE_V2,
    PROFILE_ENDPOINT_STATE_OF_CHARGE,
    REDIRECT_URI,
    SCOPE,
    TOKEN_URL,
)

_LOGGER = logging.getLogger(__name__)


class BoschFlowAPIError(Exception):
    """Raised when the Bosch API returns an unexpected error."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class BoschFlowAuthError(BoschFlowAPIError):
    """Raised when authentication fails."""


class BoschFlowAIOAPI:
    """Low-level API used during config flow (authorization code exchange)."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session
        self._access_token: str | None = None
        self._refresh_token: str | None = None
        self._token_expires_at: datetime | None = None

    @staticmethod
    def generate_pkce_pair() -> tuple[str, str]:
        verifier = (
            base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8").rstrip("=")
        )
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("utf-8")).digest())
            .decode("utf-8")
            .rstrip("=")
        )
        return verifier, challenge

    @staticmethod
    def build_auth_url(code_challenge: str) -> str:
        nonce = (
            base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8").rstrip("=")
        )
        state = (
            base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8").rstrip("=")
        )
        params = {
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "scope": SCOPE,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "kc_idp_hint": "skid",
            "prompt": "login",
            "nonce": nonce,
            "state": state,
        }
        return f"{AUTH_URL}?{urlencode(params)}"

    async def exchange_code_for_token(
        self, authorization_code: str, code_verifier: str
    ) -> dict[str, Any]:
        payload = {
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "code": authorization_code,
            "code_verifier": code_verifier,
            "redirect_uri": REDIRECT_URI,
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
        try:
            async with async_timeout.timeout(30):
                async with self._session.post(
                    TOKEN_URL, data=payload, headers=headers
                ) as response:
                    body = await response.text()
                    if response.status != 200:
                        _LOGGER.error("Token exchange failed: %s %s", response.status, body)
                        raise BoschFlowAuthError(
                            f"Token exchange failed ({response.status})", response.status
                        )
                    token_data: dict[str, Any] = await response.json()
        except aiohttp.ClientError as err:
            raise BoschFlowAuthError(f"Token exchange connection error: {err}") from err

        self._access_token = token_data["access_token"]
        self._refresh_token = token_data["refresh_token"]
        expires_in = int(token_data.get("expires_in", 7200))
        self._token_expires_at = datetime.now() + timedelta(seconds=expires_in)
        return token_data

    async def refresh_access_token(self) -> dict[str, Any]:
        if not self._refresh_token:
            raise BoschFlowAuthError("No refresh token available")
        payload = {
            "grant_type": "refresh_token",
            "client_id": CLIENT_ID,
            "refresh_token": self._refresh_token,
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
        async with async_timeout.timeout(30):
            async with self._session.post(
                TOKEN_URL, data=payload, headers=headers
            ) as response:
                body = await response.text()
                if response.status != 200:
                    _LOGGER.error("Token refresh failed: %s %s", response.status, body)
                    raise BoschFlowAuthError(
                        f"Token refresh failed ({response.status})", response.status
                    )
                token_data: dict[str, Any] = await response.json()

        self._access_token = token_data["access_token"]
        if "refresh_token" in token_data:
            self._refresh_token = token_data["refresh_token"]
        expires_in = int(token_data.get("expires_in", 7200))
        self._token_expires_at = datetime.now() + timedelta(seconds=expires_in)
        return token_data

    async def _request(
        self,
        method: str,
        path: str,
        *,
        base: str = PROFILE_API_BASE_URL,
        **kwargs: Any,
    ) -> dict[str, Any] | None:
        if not self._access_token:
            raise BoschFlowAuthError("No access token available")
        url = f"{base}{path}"
        headers = dict(kwargs.pop("headers", {}))
        headers["Authorization"] = f"Bearer {self._access_token}"
        headers.setdefault("Content-Type", "application/json")

        try:
            async with async_timeout.timeout(30):
                async with self._session.request(
                    method, url, headers=headers, **kwargs
                ) as response:
                    if response.status == 401:
                        await self.refresh_access_token()
                        headers["Authorization"] = f"Bearer {self._access_token}"
                        async with self._session.request(
                            method, url, headers=headers, **kwargs
                        ) as retry:
                            if retry.status == 404:
                                return None
                            retry.raise_for_status()
                            return await retry.json()
                    if response.status == 404:
                        return None
                    response.raise_for_status()
                    return await response.json()
        except aiohttp.ClientResponseError as err:
            if err.status == 404:
                return None
            raise BoschFlowAPIError(f"API error: {err}", err.status) from err
        except aiohttp.ClientError as err:
            raise BoschFlowAPIError(f"Connection error: {err}") from err

    async def get_bikes(self) -> list[dict[str, Any]]:
        data = await self._request("GET", PROFILE_ENDPOINT_BIKE_PROFILE)
        if not data:
            return []
        bikes = data.get("data")
        return bikes if isinstance(bikes, list) else []

    async def get_bike_pass(self, bike_id: str) -> dict[str, Any] | None:
        data = await self._request(
            "GET", BIKEPASS_ENDPOINT_PASSES, base=BIKEPASS_API_BASE_URL
        )
        if not data:
            return None
        for item in data.get("bikePasses", []):
            if item.get("bikeId") == bike_id:
                return item
        return None


class BoschFlowOAuthAPI:
    """Authenticated API using Home Assistant OAuth2 session storage."""

    def __init__(self, oauth_session: OAuth2Session) -> None:
        self._oauth_session = oauth_session

    async def _request(
        self,
        method: str,
        path: str,
        *,
        base: str = PROFILE_API_BASE_URL,
        **kwargs: Any,
    ) -> dict[str, Any] | None:
        url = f"{base}{path}"
        headers = kwargs.pop("headers", {})
        headers.setdefault("Content-Type", "application/json")
        try:
            async with async_timeout.timeout(30):
                res = await self._oauth_session.async_request(
                    method, url, headers=headers, **kwargs
                )
        except aiohttp.ClientError as err:
            raise BoschFlowAPIError(f"Connection error: {err}") from err

        if res.status == 404:
            return None
        try:
            res.raise_for_status()
        except aiohttp.ClientResponseError as err:
            if err.status == 429:
                _LOGGER.warning("Rate limited by Bosch API: %s", url)
                return {}
            raise BoschFlowAPIError(f"API error: {err}", err.status) from err

        return await res.json()

    async def get_subscription_active(self) -> bool:
        try:
            data = await self._request(
                "GET",
                IN_APP_PURCHASE_ENDPOINT_STATE,
                base=IN_APP_PURCHASE_API_BASE_URL,
            )
        except BoschFlowAPIError:
            return False
        return bool(data and data.get("status"))

    async def get_bike_profile(self, bike_id: str) -> dict[str, Any] | None:
        return await self._request("GET", f"{PROFILE_ENDPOINT_BIKE_PROFILE_V2}/{bike_id}")

    async def get_state_of_charge(self, bike_id: str) -> dict[str, Any] | None:
        return await self._request("GET", f"{PROFILE_ENDPOINT_STATE_OF_CHARGE}/{bike_id}")

    async def get_bike_pass(self, bike_id: str) -> dict[str, Any] | None:
        data = await self._request(
            "GET", BIKEPASS_ENDPOINT_PASSES, base=BIKEPASS_API_BASE_URL
        )
        if not data:
            return None
        for item in data.get("bikePasses", []):
            if item.get("bikeId") == bike_id:
                return item
        return None
