"""Async Bosch eBike Flow API client."""

from __future__ import annotations

import base64
import hashlib
import logging
import secrets
import time
from collections.abc import Awaitable, Callable
from typing import Any
from urllib.parse import urlencode

import aiohttp
import async_timeout

from .const import (
    AUTH_URL,
    CLIENT_ID,
    ENDPOINT_BIKE_PROFILE,
    ENDPOINT_STATE_OF_CHARGE,
    PROFILE_API_BASE_URL,
    REDIRECT_URI,
    SCOPE,
    TOKEN_EXPIRES_AT,
    TOKEN_EXPIRES_IN,
    TOKEN_REFRESH_EXPIRES_AT,
    TOKEN_REFRESH_EXPIRES_IN,
    TOKEN_URL,
)

_LOGGER = logging.getLogger(__name__)

TokenUpdateCallback = Callable[[dict[str, Any]], Awaitable[None]]


class BoschEBikeAPIError(Exception):
    """Base Bosch Flow API exception."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        """Initialize the error."""
        super().__init__(message)
        self.status_code = status_code


class BoschEBikeAuthError(BoschEBikeAPIError):
    """Authentication failure."""


class BoschEBikeAPI:
    """Client for the unofficial Bosch Flow endpoints."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        token: dict[str, Any] | None = None,
        token_update_callback: TokenUpdateCallback | None = None,
    ) -> None:
        """Initialize the client."""
        self._session = session
        self._token = token.copy() if token else {}
        self._token_update_callback = token_update_callback

    @property
    def token(self) -> dict[str, Any]:
        """Return the current token payload."""
        return self._token.copy()

    @property
    def access_token(self) -> str | None:
        """Return the current access token."""
        return self._token.get("access_token")

    @property
    def refresh_token(self) -> str | None:
        """Return the current refresh token."""
        return self._token.get("refresh_token")

    @staticmethod
    def generate_pkce_pair() -> tuple[str, str]:
        """Generate a PKCE verifier/challenge pair."""
        code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(
            "utf-8"
        ).rstrip("=")
        code_challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode("utf-8")).digest()
        ).decode("utf-8").rstrip("=")
        return code_verifier, code_challenge

    @staticmethod
    def build_auth_url(code_challenge: str) -> str:
        """Build the Bosch authorization URL."""
        params = {
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "scope": SCOPE,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "kc_idp_hint": "skid",
            "prompt": "login",
            "nonce": base64.urlsafe_b64encode(secrets.token_bytes(32))
            .decode("utf-8")
            .rstrip("="),
            "state": base64.urlsafe_b64encode(secrets.token_bytes(32))
            .decode("utf-8")
            .rstrip("="),
        }
        return f"{AUTH_URL}?{urlencode(params)}"

    async def async_exchange_code_for_token(
        self,
        authorization_code: str,
        code_verifier: str,
    ) -> dict[str, Any]:
        """Exchange an authorization code for tokens."""
        data = {
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "code": authorization_code,
            "code_verifier": code_verifier,
            "redirect_uri": REDIRECT_URI,
        }

        token_data = await self._async_fetch_token(data)
        await self._async_set_token(token_data)
        return self.token

    async def async_refresh_access_token(self) -> dict[str, Any]:
        """Refresh the access token."""
        refresh_token = self.refresh_token
        if not refresh_token:
            raise BoschEBikeAuthError("Missing refresh token")

        token_data = await self._async_fetch_token(
            {
                "grant_type": "refresh_token",
                "client_id": CLIENT_ID,
                "refresh_token": refresh_token,
            }
        )
        await self._async_set_token(token_data)
        return self.token

    async def _async_fetch_token(self, data: dict[str, Any]) -> dict[str, Any]:
        """Fetch a token payload from Bosch."""
        headers = {
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        }

        try:
            async with async_timeout.timeout(15):
                async with self._session.post(
                    TOKEN_URL,
                    data=data,
                    headers=headers,
                ) as response:
                    if response.status != 200:
                        body = await response.text()
                        raise BoschEBikeAuthError(
                            f"Token request failed: {response.status} {body}",
                            response.status,
                        )

                    payload = await response.json()
        except aiohttp.ClientError as err:
            raise BoschEBikeAuthError(f"Token request failed: {err}") from err

        return self._normalize_token_payload(payload)

    async def _async_set_token(self, token: dict[str, Any]) -> None:
        """Store and persist the latest token payload."""
        self._token = token.copy()
        if self._token_update_callback is not None:
            await self._token_update_callback(self._token)

    @staticmethod
    def _normalize_token_payload(payload: dict[str, Any]) -> dict[str, Any]:
        """Normalize Bosch token payload fields."""
        normalized = payload.copy()

        expires_in = int(normalized.get(TOKEN_EXPIRES_IN, 7200))
        normalized[TOKEN_EXPIRES_IN] = expires_in
        normalized[TOKEN_EXPIRES_AT] = time.time() + expires_in

        refresh_expires_in = normalized.get(TOKEN_REFRESH_EXPIRES_IN)
        if refresh_expires_in is not None:
            refresh_expires_in = int(refresh_expires_in)
            normalized[TOKEN_REFRESH_EXPIRES_IN] = refresh_expires_in
            if refresh_expires_in > 0:
                normalized[TOKEN_REFRESH_EXPIRES_AT] = time.time() + refresh_expires_in

        return normalized

    async def _async_ensure_valid_token(self) -> None:
        """Refresh the token before it expires."""
        expires_at = self._token.get(TOKEN_EXPIRES_AT)
        if expires_at is None:
            if self.refresh_token:
                await self.async_refresh_access_token()
            return

        if float(expires_at) - time.time() < 600:
            _LOGGER.debug("Refreshing Bosch Flow token before expiry")
            await self.async_refresh_access_token()

    async def _async_request_json(
        self,
        method: str,
        endpoint: str,
        *,
        retry_on_auth: bool = True,
        expected_none_statuses: set[int] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any] | list[Any] | None:
        """Make an authenticated request and parse JSON."""
        await self._async_ensure_valid_token()

        access_token = self.access_token
        if not access_token:
            raise BoschEBikeAuthError("Missing access token")

        url = f"{PROFILE_API_BASE_URL}{endpoint}"
        headers = kwargs.pop("headers", {})
        headers.update(
            {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            }
        )

        try:
            async with async_timeout.timeout(15):
                async with self._session.request(
                    method,
                    url,
                    headers=headers,
                    **kwargs,
                ) as response:
                    if (
                        retry_on_auth
                        and response.status == 401
                        and self.refresh_token is not None
                    ):
                        _LOGGER.debug("Bosch Flow returned 401, refreshing token")
                        await self.async_refresh_access_token()
                        return await self._async_request_json(
                            method,
                            endpoint,
                            retry_on_auth=False,
                            expected_none_statuses=expected_none_statuses,
                            **kwargs,
                        )

                    if (
                        expected_none_statuses is not None
                        and response.status in expected_none_statuses
                    ):
                        return None

                    if response.status in (401, 403):
                        body = await response.text()
                        raise BoschEBikeAuthError(
                            f"Authentication failed: {response.status} {body}",
                            response.status,
                        )

                    response.raise_for_status()
                    return await response.json()
        except aiohttp.ClientResponseError as err:
            raise BoschEBikeAPIError(
                f"Bosch Flow request failed: {err}",
                err.status,
            ) from err
        except aiohttp.ClientError as err:
            raise BoschEBikeAPIError(f"Connection failed: {err}") from err

    async def async_get_bikes(self) -> list[dict[str, Any]]:
        """Return all bikes linked to the Bosch Flow account."""
        response = await self._async_request_json("GET", ENDPOINT_BIKE_PROFILE)
        if not isinstance(response, dict):
            return []

        bikes = response.get("data", [])
        return bikes if isinstance(bikes, list) else []

    async def async_get_bike_profile(self, bike_id: str) -> dict[str, Any]:
        """Fetch the Bosch bike profile."""
        response = await self._async_request_json(
            "GET",
            f"{ENDPOINT_BIKE_PROFILE}/{bike_id}",
        )
        if not isinstance(response, dict):
            raise BoschEBikeAPIError("Unexpected bike profile response")

        return response

    async def async_get_state_of_charge(self, bike_id: str) -> dict[str, Any] | None:
        """Fetch live state-of-charge data when Bosch exposes it."""
        response = await self._async_request_json(
            "GET",
            f"{ENDPOINT_STATE_OF_CHARGE}/{bike_id}",
            expected_none_statuses={403, 404},
        )
        return response if isinstance(response, dict) else None
