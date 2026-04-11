"""HTTP client for the Bosch eBike Flow cloud API."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import secrets
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import urlencode

import aiohttp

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

TokenUpdateCallback = Callable[[str | None, str | None], Awaitable[None] | None]


class BoschEBikeAPIError(Exception):
    """Raised when Bosch API communication fails."""


class BoschEBikeAuthError(BoschEBikeAPIError):
    """Raised when Bosch authentication fails."""


class BoschEBikeAPI:
    """Small async client for Bosch Flow endpoints."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        access_token: str | None = None,
        refresh_token: str | None = None,
        token_update_callback: TokenUpdateCallback | None = None,
    ) -> None:
        """Initialize the Bosch client."""
        self._session = session
        self._access_token = access_token
        self._refresh_token = refresh_token
        self._token_expires_at: datetime | None = None
        self._token_update_callback = token_update_callback

    @staticmethod
    def generate_pkce_pair() -> tuple[str, str]:
        """Generate a PKCE verifier/challenge pair."""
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
            "nonce": BoschEBikeAPI._random_urlsafe_token(),
            "state": BoschEBikeAPI._random_urlsafe_token(),
        }
        return f"{AUTH_URL}?{urlencode(params)}"

    @staticmethod
    def _random_urlsafe_token() -> str:
        """Generate a URL-safe token without padding."""
        return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8").rstrip(
            "="
        )

    async def exchange_code_for_token(
        self,
        authorization_code: str,
        code_verifier: str,
    ) -> dict[str, Any]:
        """Exchange an authorization code for access and refresh tokens."""
        payload = {
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "code": authorization_code,
            "code_verifier": code_verifier,
            "redirect_uri": REDIRECT_URI,
        }
        return await self._token_request(payload)

    async def refresh_access_token(self) -> dict[str, Any]:
        """Refresh the current access token."""
        if not self._refresh_token:
            raise BoschEBikeAuthError("No refresh token available")

        payload = {
            "grant_type": "refresh_token",
            "client_id": CLIENT_ID,
            "refresh_token": self._refresh_token,
        }
        return await self._token_request(payload)

    async def _token_request(self, payload: dict[str, str]) -> dict[str, Any]:
        """Send a token request to Bosch auth."""
        headers = {
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        }

        try:
            async with asyncio.timeout(15):
                async with self._session.post(
                    TOKEN_URL,
                    data=payload,
                    headers=headers,
                ) as response:
                    if response.status != 200:
                        body = await response.text()
                        raise BoschEBikeAuthError(
                            f"Token request failed ({response.status}): {body}"
                        )

                    token_data = await response.json()
        except TimeoutError as err:
            raise BoschEBikeAuthError("Timed out contacting Bosch auth server") from err
        except aiohttp.ClientError as err:
            raise BoschEBikeAuthError(f"Failed to contact Bosch auth server: {err}") from err

        self._access_token = token_data.get("access_token")
        self._refresh_token = token_data.get("refresh_token", self._refresh_token)

        expires_in = int(token_data.get("expires_in", 7200))
        self._token_expires_at = datetime.now() + timedelta(seconds=expires_in)

        await self._notify_tokens_updated()
        return token_data

    async def ensure_valid_token(self) -> None:
        """Ensure the client has a working access token."""
        if self._access_token and self._token_expires_at:
            if self._token_expires_at - datetime.now() > timedelta(minutes=10):
                return

        if self._refresh_token:
            await self.refresh_access_token()
            return

        if not self._access_token:
            raise BoschEBikeAuthError("No access token available")

    async def _notify_tokens_updated(self) -> None:
        """Persist token updates if a callback was provided."""
        if not self._token_update_callback:
            return

        result = self._token_update_callback(self._access_token, self._refresh_token)
        if isinstance(result, Awaitable):
            await result

    async def _api_request(
        self,
        method: str,
        endpoint: str,
        *,
        allow_404: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any] | None:
        """Perform an authenticated Bosch API request."""
        await self.ensure_valid_token()

        headers = kwargs.pop("headers", {})
        headers.update(
            {
                "Authorization": f"Bearer {self._access_token}",
                "Content-Type": "application/json",
            }
        )

        url = f"{API_BASE_URL}{endpoint}"
        try:
            async with asyncio.timeout(15):
                async with self._session.request(
                    method,
                    url,
                    headers=headers,
                    **kwargs,
                ) as response:
                    if response.status == 401 and self._refresh_token:
                        _LOGGER.debug("Received 401 from Bosch API, refreshing token")
                        await self.refresh_access_token()
                        headers["Authorization"] = f"Bearer {self._access_token}"
                        async with self._session.request(
                            method,
                            url,
                            headers=headers,
                            **kwargs,
                        ) as retry_response:
                            return await self._handle_response(
                                retry_response, endpoint, allow_404
                            )

                    return await self._handle_response(response, endpoint, allow_404)
        except TimeoutError as err:
            raise BoschEBikeAPIError(f"Timed out calling Bosch API endpoint {endpoint}") from err
        except aiohttp.ClientError as err:
            raise BoschEBikeAPIError(
                f"Failed to call Bosch API endpoint {endpoint}: {err}"
            ) from err

    async def _handle_response(
        self,
        response: aiohttp.ClientResponse,
        endpoint: str,
        allow_404: bool,
    ) -> dict[str, Any] | None:
        """Normalize Bosch API responses."""
        if response.status == 404 and allow_404:
            return None

        if response.status >= 400:
            body = await response.text()
            raise BoschEBikeAPIError(
                f"Bosch API request failed for {endpoint} "
                f"({response.status}): {body}"
            )

        return await response.json()

    async def get_bikes(self) -> list[dict[str, Any]]:
        """Fetch bikes visible to the authenticated account."""
        response = await self._api_request("GET", ENDPOINT_BIKE_PROFILE)
        if not response:
            return []
        return response.get("data", [])

    async def get_bike_profile(self, bike_id: str) -> dict[str, Any]:
        """Fetch a detailed bike profile."""
        response = await self._api_request("GET", f"{ENDPOINT_BIKE_PROFILE}/{bike_id}")
        if response is None:
            raise BoschEBikeAPIError(f"Bike profile not found for {bike_id}")
        return response

    async def get_state_of_charge(self, bike_id: str) -> dict[str, Any] | None:
        """Fetch live state-of-charge data if the bike is online."""
        return await self._api_request(
            "GET",
            f"{ENDPOINT_STATE_OF_CHARGE}/{bike_id}",
            allow_404=True,
        )

    @property
    def access_token(self) -> str | None:
        """Return the current access token."""
        return self._access_token

    @property
    def refresh_token(self) -> str | None:
        """Return the current refresh token."""
        return self._refresh_token
