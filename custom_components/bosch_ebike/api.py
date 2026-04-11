"""API client for the Bosch eBike Flow cloud service."""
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

from .const import (
    AUTH_URL,
    TOKEN_URL,
    CLIENT_ID,
    REDIRECT_URI,
    SCOPE,
    PROFILE_API_BASE,
    ACTIVITY_API_BASE,
    ENDPOINT_BIKE_PROFILE,
    ENDPOINT_STATE_OF_CHARGE,
    ENDPOINT_ACTIVITIES,
    TOKEN_REFRESH_BUFFER_SEC,
)

_LOGGER = logging.getLogger(__name__)


class BoschEBikeAPIError(Exception):
    """Base exception for Bosch eBike API errors."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class BoschEBikeAuthError(BoschEBikeAPIError):
    """Authentication error."""


class BoschEBikeAPI:
    """Async API client for the Bosch eBike Flow cloud."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        access_token: str | None = None,
        refresh_token: str | None = None,
    ) -> None:
        self._session = session
        self._access_token = access_token
        self._refresh_token = refresh_token
        self._token_expires_at: datetime | None = None

    # ------------------------------------------------------------------
    # OAuth2 + PKCE helpers
    # ------------------------------------------------------------------

    @staticmethod
    def generate_pkce_pair() -> tuple[str, str]:
        """Return *(code_verifier, code_challenge)* for PKCE S256."""
        code_verifier = (
            base64.urlsafe_b64encode(secrets.token_bytes(32))
            .decode("utf-8")
            .rstrip("=")
        )
        code_challenge = (
            base64.urlsafe_b64encode(
                hashlib.sha256(code_verifier.encode("utf-8")).digest()
            )
            .decode("utf-8")
            .rstrip("=")
        )
        return code_verifier, code_challenge

    @staticmethod
    def build_auth_url(code_challenge: str) -> str:
        """Build the Bosch OAuth2 authorization URL."""
        nonce = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8").rstrip("=")
        state = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8").rstrip("=")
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
        """Exchange an authorization code for access + refresh tokens."""
        data = {
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "code": authorization_code,
            "code_verifier": code_verifier,
            "redirect_uri": REDIRECT_URI,
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}

        try:
            async with async_timeout.timeout(15):
                async with self._session.post(TOKEN_URL, data=data, headers=headers) as resp:
                    if resp.status != 200:
                        body = await resp.text()
                        raise BoschEBikeAuthError(
                            f"Token exchange failed ({resp.status}): {body}",
                            resp.status,
                        )
                    token_data = await resp.json()
        except aiohttp.ClientError as err:
            raise BoschEBikeAuthError(f"Token exchange request failed: {err}") from err

        self._apply_token_data(token_data)
        return token_data

    async def refresh_access_token(self) -> dict[str, Any]:
        """Use the refresh token to obtain a fresh access token."""
        if not self._refresh_token:
            raise BoschEBikeAuthError("No refresh token available")

        data = {
            "grant_type": "refresh_token",
            "client_id": CLIENT_ID,
            "refresh_token": self._refresh_token,
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}

        try:
            async with async_timeout.timeout(15):
                async with self._session.post(TOKEN_URL, data=data, headers=headers) as resp:
                    resp.raise_for_status()
                    token_data = await resp.json()
        except aiohttp.ClientError as err:
            raise BoschEBikeAuthError(f"Token refresh failed: {err}") from err

        self._apply_token_data(token_data)
        return token_data

    async def _ensure_valid_token(self) -> None:
        """Refresh the token proactively before it expires."""
        if self._token_expires_at is not None:
            remaining = (self._token_expires_at - datetime.now()).total_seconds()
            if remaining < TOKEN_REFRESH_BUFFER_SEC:
                await self.refresh_access_token()
        elif self._refresh_token:
            await self.refresh_access_token()

    def _apply_token_data(self, token_data: dict[str, Any]) -> None:
        self._access_token = token_data["access_token"]
        self._refresh_token = token_data.get("refresh_token", self._refresh_token)
        expires_in = token_data.get("expires_in", 7200)
        self._token_expires_at = datetime.now() + timedelta(seconds=expires_in)

    # ------------------------------------------------------------------
    # Generic request helper
    # ------------------------------------------------------------------

    async def _request(
        self,
        method: str,
        endpoint: str,
        base: str = PROFILE_API_BASE,
        **kwargs: Any,
    ) -> dict[str, Any] | None:
        await self._ensure_valid_token()

        if not self._access_token:
            raise BoschEBikeAuthError("No access token available")

        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self._access_token}"
        headers.setdefault("Content-Type", "application/json")
        url = f"{base}{endpoint}"

        try:
            async with async_timeout.timeout(15):
                async with self._session.request(method, url, headers=headers, **kwargs) as resp:
                    if resp.status == 401:
                        await self.refresh_access_token()
                        headers["Authorization"] = f"Bearer {self._access_token}"
                        async with self._session.request(method, url, headers=headers, **kwargs) as retry:
                            retry.raise_for_status()
                            return await retry.json()

                    if resp.status == 404:
                        return None

                    resp.raise_for_status()
                    return await resp.json()

        except aiohttp.ClientResponseError as err:
            raise BoschEBikeAPIError(f"API request failed: {err}", err.status) from err
        except aiohttp.ClientError as err:
            raise BoschEBikeAPIError(f"Connection failed: {err}") from err

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    async def get_bikes(self) -> list[dict[str, Any]]:
        """Return the list of bikes registered in the user's account."""
        response = await self._request("GET", ENDPOINT_BIKE_PROFILE)
        if not response:
            return []
        return response.get("data", [])

    async def get_bike_profile(self, bike_id: str) -> dict[str, Any] | None:
        """Return the full profile for a single bike."""
        return await self._request("GET", f"{ENDPOINT_BIKE_PROFILE}/{bike_id}")

    async def get_state_of_charge(self, bike_id: str) -> dict[str, Any] | None:
        """Return live state-of-charge data (requires ConnectModule or bike online)."""
        try:
            return await self._request("GET", f"{ENDPOINT_STATE_OF_CHARGE}/{bike_id}")
        except BoschEBikeAPIError:
            return None

    async def get_recent_activities(self, bike_id: str, count: int = 10) -> list[dict[str, Any]]:
        """Return the most recent ride activities for a bike."""
        response = await self._request(
            "GET",
            f"{ENDPOINT_ACTIVITIES}?page=0&size={count}&sort=-startTime&include-polyline=false",
            base=ACTIVITY_API_BASE,
        )
        if not response:
            return []
        activities = []
        for item in response.get("data", []):
            if item.get("attributes", {}).get("bikeId") == bike_id:
                activities.append(item)
        return activities

    # ------------------------------------------------------------------
    # Token accessors (for persisting in config entry)
    # ------------------------------------------------------------------

    @property
    def access_token(self) -> str | None:
        return self._access_token

    @property
    def refresh_token(self) -> str | None:
        return self._refresh_token
