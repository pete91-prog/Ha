"""API client for Bosch eBike Flow."""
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
    PROFILE_API_BASE_URL,
    ACTIVITY_API_BASE_URL,
    IN_APP_PURCHASE_API_BASE_URL,
    ENDPOINT_BIKE_PROFILE,
    ENDPOINT_BIKE_PROFILE_V2,
    ENDPOINT_STATE_OF_CHARGE,
    ENDPOINT_ACTIVITIES,
    ENDPOINT_SUBSCRIPTION_STATUS,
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
    """API client for Bosch eBike Flow."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session
        self._access_token: str | None = None
        self._refresh_token: str | None = None
        self._token_expires_at: datetime | None = None

    @staticmethod
    def generate_pkce_pair() -> tuple[str, str]:
        """Generate PKCE code verifier and challenge for OAuth2."""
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
        """Build the OAuth2 authorization URL."""
        nonce = (
            base64.urlsafe_b64encode(secrets.token_bytes(32))
            .decode("utf-8")
            .rstrip("=")
        )
        state = (
            base64.urlsafe_b64encode(secrets.token_bytes(32))
            .decode("utf-8")
            .rstrip("=")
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
        """Exchange authorization code for access and refresh tokens."""
        data = {
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "code": authorization_code,
            "code_verifier": code_verifier,
            "redirect_uri": REDIRECT_URI,
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}

        try:
            async with async_timeout.timeout(10):
                async with self._session.post(
                    TOKEN_URL, data=data, headers=headers
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise BoschEBikeAuthError(
                            f"Token exchange failed ({response.status}): {error_text}"
                        )

                    token_data = await response.json()
                    self._access_token = token_data["access_token"]
                    self._refresh_token = token_data.get("refresh_token")

                    expires_in = token_data.get("expires_in", 7200)
                    self._token_expires_at = datetime.now() + timedelta(
                        seconds=expires_in
                    )

                    return token_data

        except aiohttp.ClientError as err:
            raise BoschEBikeAuthError(f"Failed to exchange code: {err}") from err

    async def refresh_access_token(self) -> dict[str, Any]:
        """Refresh the access token using the refresh token."""
        if not self._refresh_token:
            raise BoschEBikeAuthError("No refresh token available")

        data = {
            "grant_type": "refresh_token",
            "client_id": CLIENT_ID,
            "refresh_token": self._refresh_token,
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}

        try:
            async with async_timeout.timeout(10):
                async with self._session.post(
                    TOKEN_URL, data=data, headers=headers
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise BoschEBikeAuthError(
                            f"Token refresh failed ({response.status}): {error_text}"
                        )

                    token_data = await response.json()
                    self._access_token = token_data["access_token"]
                    self._refresh_token = token_data.get(
                        "refresh_token", self._refresh_token
                    )

                    expires_in = token_data.get("expires_in", 7200)
                    self._token_expires_at = datetime.now() + timedelta(
                        seconds=expires_in
                    )

                    return token_data

        except aiohttp.ClientError as err:
            raise BoschEBikeAuthError(f"Failed to refresh token: {err}") from err

    def set_tokens(
        self, access_token: str, refresh_token: str, expires_at: float
    ) -> None:
        """Set tokens from stored config entry data."""
        self._access_token = access_token
        self._refresh_token = refresh_token
        self._token_expires_at = datetime.fromtimestamp(expires_at)

    async def _api_request(
        self,
        method: str,
        endpoint: str,
        base: str = PROFILE_API_BASE_URL,
        **kwargs: Any,
    ) -> dict[str, Any] | None:
        """Make an authenticated API request with automatic token refresh."""
        if not self._access_token:
            raise BoschEBikeAuthError("No access token available")

        if self._token_expires_at and datetime.now() >= self._token_expires_at:
            _LOGGER.debug("Token expired, refreshing")
            await self.refresh_access_token()

        headers = kwargs.pop("headers", {})
        headers.update(
            {
                "Authorization": f"Bearer {self._access_token}",
                "Content-Type": "application/json",
            }
        )

        url = f"{base}{endpoint}"

        try:
            async with async_timeout.timeout(10):
                async with self._session.request(
                    method, url, headers=headers, **kwargs
                ) as response:
                    if response.status == 401:
                        _LOGGER.debug("Got 401, attempting token refresh")
                        await self.refresh_access_token()
                        headers["Authorization"] = f"Bearer {self._access_token}"
                        async with self._session.request(
                            method, url, headers=headers, **kwargs
                        ) as retry_response:
                            retry_response.raise_for_status()
                            return await retry_response.json()

                    if response.status == 404:
                        _LOGGER.debug("Resource not found: %s", endpoint)
                        return None

                    if response.status == 429:
                        _LOGGER.warning("Rate limited on %s", endpoint)
                        return None

                    response.raise_for_status()
                    return await response.json()

        except aiohttp.ClientResponseError as err:
            raise BoschEBikeAPIError(
                f"API request failed: {err}", err.status
            ) from err
        except aiohttp.ClientError as err:
            raise BoschEBikeAPIError(f"Connection failed: {err}") from err

    async def get_bikes(self) -> list[dict[str, Any]]:
        """Get all bikes for the authenticated user."""
        response = await self._api_request("GET", ENDPOINT_BIKE_PROFILE)
        if not response:
            return []
        return response.get("data", [])

    async def get_bike_profile(self, bike_id: str) -> dict[str, Any] | None:
        """Get detailed bike profile (v2 endpoint)."""
        return await self._api_request("GET", f"{ENDPOINT_BIKE_PROFILE_V2}/{bike_id}")

    async def get_state_of_charge(self, bike_id: str) -> dict[str, Any] | None:
        """Get live state of charge from ConnectModule."""
        try:
            return await self._api_request(
                "GET", f"{ENDPOINT_STATE_OF_CHARGE}/{bike_id}"
            )
        except BoschEBikeAPIError as err:
            if err.status_code == 404:
                return None
            raise

    async def get_subscription_status(self) -> bool:
        """Check if the user has a Flow+ subscription."""
        try:
            response = await self._api_request(
                "GET",
                ENDPOINT_SUBSCRIPTION_STATUS,
                base=IN_APP_PURCHASE_API_BASE_URL,
            )
            return response is not None and bool(response.get("status", False))
        except (BoschEBikeAPIError, Exception):
            _LOGGER.debug("Could not fetch subscription status, assuming no subscription")
            return False

    async def get_recent_activities(
        self, bike_id: str, page_size: int = 30
    ) -> list[dict[str, Any]]:
        """Get the most recent activities for a bike."""
        response = await self._api_request(
            "GET",
            f"{ENDPOINT_ACTIVITIES}?page=0&size={page_size}&sort=-startTime&include-polyline=false",
            base=ACTIVITY_API_BASE_URL,
        )
        if not response:
            return []

        return [
            item
            for item in response.get("data", [])
            if item.get("attributes", {}).get("bikeId") == bike_id
        ]

    @property
    def access_token(self) -> str | None:
        return self._access_token

    @property
    def refresh_token(self) -> str | None:
        return self._refresh_token

    @property
    def token_expires_at(self) -> datetime | None:
        return self._token_expires_at
