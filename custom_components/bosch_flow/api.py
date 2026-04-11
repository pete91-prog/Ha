"""API client for Bosch eBike Flow."""

from __future__ import annotations

import base64
import hashlib
import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlencode

import aiohttp
import async_timeout

from .const import (
    API_BASE_URL,
    AUTH_URL,
    CLIENT_ID,
    ENDPOINT_BIKE_PROFILE,
    ENDPOINT_STATE_OF_CHARGE,
    REDIRECT_URI,
    SCOPE,
    TOKEN_URL,
)

_LOGGER = logging.getLogger(__name__)


class BoschFlowApiError(Exception):
    """Base exception for Bosch Flow API failures."""


class BoschFlowAuthError(BoschFlowApiError):
    """Authentication or token errors."""


class BoschFlowAPI:
    """Client for Bosch Flow cloud endpoints."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        access_token: str | None = None,
        refresh_token: str | None = None,
    ) -> None:
        """Initialize Bosch Flow API client."""
        self._session = session
        self._access_token = access_token
        self._refresh_token = refresh_token
        self._token_expires_at: datetime | None = None

    @staticmethod
    def generate_pkce_pair() -> tuple[str, str]:
        """Generate PKCE verifier/challenge values."""
        code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip("=")
        code_challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(code_verifier.encode()).digest())
            .decode()
            .rstrip("=")
        )
        return code_verifier, code_challenge

    @staticmethod
    def build_auth_url(code_challenge: str) -> str:
        """Build login URL for Bosch auth."""
        params = {
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "scope": SCOPE,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "kc_idp_hint": "skid",
            "prompt": "login",
            "nonce": base64.urlsafe_b64encode(secrets.token_bytes(16)).decode().rstrip("="),
            "state": base64.urlsafe_b64encode(secrets.token_bytes(16)).decode().rstrip("="),
        }
        return f"{AUTH_URL}?{urlencode(params)}"

    def _set_token_data(self, token_data: dict[str, Any]) -> None:
        """Store access/refresh token details from OAuth response."""
        self._access_token = token_data["access_token"]
        self._refresh_token = token_data.get("refresh_token", self._refresh_token)
        expires_in = token_data.get("expires_in", 7200)
        self._token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

    async def exchange_code_for_token(
        self,
        authorization_code: str,
        code_verifier: str,
    ) -> dict[str, Any]:
        """Exchange authorization code for token pair."""
        payload = {
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "code": authorization_code,
            "code_verifier": code_verifier,
            "redirect_uri": REDIRECT_URI,
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}

        try:
            async with async_timeout.timeout(20):
                async with self._session.post(TOKEN_URL, data=payload, headers=headers) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise BoschFlowAuthError(
                            f"Token exchange failed ({response.status}): {error_text}"
                        )
                    token_data = await response.json()
                    self._set_token_data(token_data)
                    return token_data
        except aiohttp.ClientError as err:
            raise BoschFlowAuthError(f"Token exchange request failed: {err}") from err

    async def refresh_access_token(self) -> dict[str, Any]:
        """Refresh access token using refresh token."""
        if not self._refresh_token:
            raise BoschFlowAuthError("No refresh token available")

        payload = {
            "grant_type": "refresh_token",
            "client_id": CLIENT_ID,
            "refresh_token": self._refresh_token,
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}

        try:
            async with async_timeout.timeout(20):
                async with self._session.post(TOKEN_URL, data=payload, headers=headers) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise BoschFlowAuthError(
                            f"Token refresh failed ({response.status}): {error_text}"
                        )
                    token_data = await response.json()
                    self._set_token_data(token_data)
                    return token_data
        except aiohttp.ClientError as err:
            raise BoschFlowAuthError(f"Token refresh request failed: {err}") from err

    async def _ensure_valid_token(self) -> None:
        """Refresh token shortly before expiration."""
        if self._token_expires_at is None:
            return

        now = datetime.now(timezone.utc)
        if self._token_expires_at - now < timedelta(minutes=5):
            _LOGGER.debug("Access token near expiry, refreshing.")
            await self.refresh_access_token()

    async def _request(self, method: str, endpoint: str, **kwargs: Any) -> dict[str, Any] | None:
        """Run an authenticated API request."""
        await self._ensure_valid_token()
        if not self._access_token:
            raise BoschFlowAuthError("No access token available")

        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self._access_token}"
        headers["Content-Type"] = "application/json"
        url = f"{API_BASE_URL}{endpoint}"

        try:
            async with async_timeout.timeout(20):
                async with self._session.request(method, url, headers=headers, **kwargs) as response:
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
            raise BoschFlowApiError(f"HTTP error while requesting {endpoint}: {err}") from err
        except aiohttp.ClientError as err:
            raise BoschFlowApiError(f"Request error while requesting {endpoint}: {err}") from err

    async def get_bikes(self) -> list[dict[str, Any]]:
        """Get all bikes available for authenticated account."""
        response = await self._request("GET", ENDPOINT_BIKE_PROFILE)
        if not response:
            return []
        return response.get("data", [])

    async def get_bike_profile(self, bike_id: str) -> dict[str, Any] | None:
        """Get profile details for one bike."""
        return await self._request("GET", f"{ENDPOINT_BIKE_PROFILE}/{bike_id}")

    async def get_state_of_charge(self, bike_id: str) -> dict[str, Any] | None:
        """Get live state of charge data for bike."""
        return await self._request("GET", f"{ENDPOINT_STATE_OF_CHARGE}/{bike_id}")

    @property
    def access_token(self) -> str | None:
        """Current access token."""
        return self._access_token

    @property
    def refresh_token(self) -> str | None:
        """Current refresh token."""
        return self._refresh_token
