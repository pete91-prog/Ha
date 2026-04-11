"""API client for Bosch eBike Flow (reverse-engineered cloud API)."""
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
    ACTIVITY_API_BASE_URL,
    AUTH_URL,
    BIKEPASS_API_BASE_URL,
    CLIENT_ID,
    ENDPOINT_ACTIVITIES,
    ENDPOINT_BIKE_PASSES,
    ENDPOINT_BIKE_PROFILE,
    ENDPOINT_STATE_OF_CHARGE,
    ENDPOINT_SUBSCRIPTION_STATUS,
    IN_APP_PURCHASE_API_BASE_URL,
    PROFILE_API_BASE_URL,
    REDIRECT_URI,
    SCOPE,
    TOKEN_REFRESH_BUFFER_SECONDS,
    TOKEN_URL,
)

_LOGGER = logging.getLogger(__name__)

MAX_ACTIVITY_PAGE_SIZE = 20


class BoschEBikeFlowError(Exception):
    """Base exception for Bosch eBike Flow API errors."""


class BoschEBikeFlowAuthError(BoschEBikeFlowError):
    """Authentication / token error."""


class BoschEBikeFlowNotFoundError(BoschEBikeFlowError):
    """Resource not found (404) – typically means the bike is offline."""


# ---------------------------------------------------------------------------
# PKCE helpers
# ---------------------------------------------------------------------------

def generate_pkce_pair() -> tuple[str, str]:
    """Return (code_verifier, code_challenge) for PKCE OAuth flow."""
    code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip("=")
    digest = hashlib.sha256(code_verifier.encode()).digest()
    code_challenge = base64.urlsafe_b64encode(digest).decode().rstrip("=")
    return code_verifier, code_challenge


def build_auth_url(code_challenge: str) -> str:
    """Build the Bosch OAuth2 authorisation URL."""
    nonce = base64.urlsafe_b64encode(secrets.token_bytes(16)).decode().rstrip("=")
    state = base64.urlsafe_b64encode(secrets.token_bytes(16)).decode().rstrip("=")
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


# ---------------------------------------------------------------------------
# Main API client
# ---------------------------------------------------------------------------

class BoschEBikeFlowAPI:
    """Async API client for the Bosch eBike Flow cloud service."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        access_token: str | None = None,
        refresh_token: str | None = None,
        token_expires_at: datetime | None = None,
    ) -> None:
        self._session = session
        self._access_token = access_token
        self._refresh_token = refresh_token
        self._token_expires_at = token_expires_at

    # ------------------------------------------------------------------
    # Token management
    # ------------------------------------------------------------------

    async def exchange_code_for_token(
        self, authorization_code: str, code_verifier: str
    ) -> dict[str, Any]:
        """Exchange an authorisation code for access + refresh tokens."""
        payload = {
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "code": authorization_code,
            "code_verifier": code_verifier,
            "redirect_uri": REDIRECT_URI,
        }
        return await self._token_request(payload)

    async def refresh_access_token(self) -> dict[str, Any]:
        """Use the refresh token to obtain a new access token."""
        if not self._refresh_token:
            raise BoschEBikeFlowAuthError("No refresh token available")
        payload = {
            "grant_type": "refresh_token",
            "client_id": CLIENT_ID,
            "refresh_token": self._refresh_token,
        }
        return await self._token_request(payload)

    async def _token_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
        try:
            async with async_timeout.timeout(15):
                async with self._session.post(TOKEN_URL, data=payload, headers=headers) as resp:
                    if resp.status != 200:
                        body = await resp.text()
                        raise BoschEBikeFlowAuthError(
                            f"Token request failed ({resp.status}): {body}"
                        )
                    data: dict[str, Any] = await resp.json()
        except aiohttp.ClientError as err:
            raise BoschEBikeFlowAuthError(f"Token request network error: {err}") from err

        self._access_token = data["access_token"]
        self._refresh_token = data.get("refresh_token", self._refresh_token)
        expires_in = data.get("expires_in", 7200)
        self._token_expires_at = datetime.now() + timedelta(seconds=expires_in)
        return data

    async def ensure_valid_token(self) -> None:
        """Proactively refresh the access token if it is close to expiry."""
        if self._token_expires_at is None:
            if self._refresh_token:
                await self.refresh_access_token()
            return
        remaining = (self._token_expires_at - datetime.now()).total_seconds()
        if remaining < TOKEN_REFRESH_BUFFER_SECONDS:
            _LOGGER.debug("Access token expiring in %.0fs – refreshing", remaining)
            await self.refresh_access_token()

    # ------------------------------------------------------------------
    # Low-level HTTP helper
    # ------------------------------------------------------------------

    async def _request(
        self,
        method: str,
        base_url: str,
        endpoint: str,
        retry_on_401: bool = True,
        **kwargs: Any,
    ) -> Any:
        await self.ensure_valid_token()
        if not self._access_token:
            raise BoschEBikeFlowAuthError("No access token available")

        url = f"{base_url}{endpoint}"
        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self._access_token}"
        headers.setdefault("Content-Type", "application/json")

        try:
            async with async_timeout.timeout(15):
                async with self._session.request(method, url, headers=headers, **kwargs) as resp:
                    if resp.status == 401 and retry_on_401:
                        _LOGGER.debug("Got 401 – refreshing token and retrying")
                        await self.refresh_access_token()
                        headers["Authorization"] = f"Bearer {self._access_token}"
                        async with self._session.request(
                            method, url, headers=headers, **kwargs
                        ) as retry:
                            return await self._handle_response(retry)
                    return await self._handle_response(resp)
        except aiohttp.ClientError as err:
            raise BoschEBikeFlowError(f"Connection error: {err}") from err

    @staticmethod
    async def _handle_response(resp: aiohttp.ClientResponse) -> Any:
        if resp.status == 404:
            raise BoschEBikeFlowNotFoundError(f"Resource not found: {resp.url}")
        if resp.status == 204:
            return None
        try:
            resp.raise_for_status()
        except aiohttp.ClientResponseError as err:
            body = await resp.text()
            raise BoschEBikeFlowError(f"API error {err.status}: {body}") from err
        content_type = resp.headers.get("Content-Type", "")
        if "application/json" in content_type:
            return await resp.json()
        return await resp.text()

    # ------------------------------------------------------------------
    # Profile / bike endpoints
    # ------------------------------------------------------------------

    async def get_bikes(self) -> list[dict[str, Any]]:
        """Return all bikes registered on the account."""
        data = await self._request("GET", PROFILE_API_BASE_URL, ENDPOINT_BIKE_PROFILE)
        return (data or {}).get("data", [])

    async def get_bike_profile(self, bike_id: str) -> dict[str, Any] | None:
        """Return the full profile for a single bike."""
        try:
            return await self._request(
                "GET", PROFILE_API_BASE_URL, f"{ENDPOINT_BIKE_PROFILE}/{bike_id}"
            )
        except BoschEBikeFlowNotFoundError:
            return None

    async def get_state_of_charge(self, bike_id: str) -> dict[str, Any] | None:
        """Return live state-of-charge from the ConnectModule (None when offline)."""
        try:
            return await self._request(
                "GET", PROFILE_API_BASE_URL, f"{ENDPOINT_STATE_OF_CHARGE}/{bike_id}"
            )
        except BoschEBikeFlowNotFoundError:
            return None

    # ------------------------------------------------------------------
    # Activity / trip endpoints
    # ------------------------------------------------------------------

    async def get_activities(
        self, page: int = 0, size: int = MAX_ACTIVITY_PAGE_SIZE
    ) -> dict[str, Any]:
        """Return a page of ride activities."""
        endpoint = f"{ENDPOINT_ACTIVITIES}?page={page}&size={size}&sort=-startTime"
        data = await self._request("GET", ACTIVITY_API_BASE_URL, endpoint)
        return data or {}

    async def get_activity_detail(self, activity_id: str) -> dict[str, Any] | None:
        """Return detailed data for a single activity."""
        try:
            return await self._request(
                "GET", ACTIVITY_API_BASE_URL, f"{ENDPOINT_ACTIVITIES}/{activity_id}/detail"
            )
        except BoschEBikeFlowNotFoundError:
            return None

    # ------------------------------------------------------------------
    # Subscription / bike-pass endpoints
    # ------------------------------------------------------------------

    async def get_subscription_status(self) -> dict[str, Any] | None:
        """Return the user's Flow+ subscription status."""
        try:
            return await self._request(
                "GET", IN_APP_PURCHASE_API_BASE_URL, ENDPOINT_SUBSCRIPTION_STATUS
            )
        except (BoschEBikeFlowError, BoschEBikeFlowNotFoundError):
            return None

    async def get_bike_passes(self) -> list[dict[str, Any]]:
        """Return bike-pass data (registration / ownership info)."""
        try:
            data = await self._request("GET", BIKEPASS_API_BASE_URL, ENDPOINT_BIKE_PASSES)
            return (data or {}).get("data", [])
        except (BoschEBikeFlowError, BoschEBikeFlowNotFoundError):
            return []

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def access_token(self) -> str | None:
        return self._access_token

    @property
    def refresh_token(self) -> str | None:
        return self._refresh_token

    @property
    def token_expires_at(self) -> datetime | None:
        return self._token_expires_at
