"""API client for Bosch eBike Flow."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import secrets
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib.parse import urlencode

import aiohttp

from .const import (
    AUTH_URL,
    CLIENT_ID,
    DEFAULT_REQUEST_TIMEOUT_SECONDS,
    ENDPOINT_BIKE_PROFILE,
    ENDPOINT_STATE_OF_CHARGE,
    PROFILE_API_BASE_URL,
    REDIRECT_URI,
    SCOPE,
    TOKEN_REFRESH_MARGIN_SECONDS,
    TOKEN_URL,
)

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class BoschFlowTokens:
    """Token state used by the Bosch API client."""

    access_token: str
    refresh_token: str | None
    expires_at: float | None


class BoschFlowApiError(Exception):
    """Base exception for Bosch Flow API issues."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        """Initialize the API error."""
        super().__init__(message)
        self.status_code = status_code


class BoschFlowAuthError(BoschFlowApiError):
    """Raised when Bosch authentication fails."""


class BoschFlowApiClient:
    """Minimal Bosch Flow API client for Home Assistant."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        *,
        access_token: str | None = None,
        refresh_token: str | None = None,
        token_expires_at: float | None = None,
        token_update_callback: Callable[[BoschFlowTokens], None] | None = None,
    ) -> None:
        """Initialize the Bosch Flow client."""
        self._session = session
        self._access_token = access_token
        self._refresh_token = refresh_token
        self._token_expires_at = token_expires_at
        self._token_update_callback = token_update_callback

    @staticmethod
    def generate_pkce_pair() -> tuple[str, str]:
        """Generate PKCE verifier and challenge."""
        code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8").rstrip("=")
        code_challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode("utf-8")).digest()
        ).decode("utf-8").rstrip("=")
        return code_verifier, code_challenge

    @staticmethod
    def build_authorization_url(code_challenge: str) -> str:
        """Build the manual Bosch OAuth authorization URL."""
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
        self,
        authorization_code: str,
        code_verifier: str,
    ) -> dict[str, Any]:
        """Exchange a Bosch authorization code for tokens."""
        data = {
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "code": authorization_code,
            "code_verifier": code_verifier,
            "redirect_uri": REDIRECT_URI,
        }
        return await self._token_request(data)

    async def refresh_access_token(self) -> dict[str, Any]:
        """Refresh the Bosch OAuth access token."""
        if not self._refresh_token:
            raise BoschFlowAuthError("No refresh token available")

        data = {
            "grant_type": "refresh_token",
            "client_id": CLIENT_ID,
            "refresh_token": self._refresh_token,
        }
        return await self._token_request(data)

    async def ensure_valid_token(self) -> None:
        """Refresh the access token when it is missing or about to expire."""
        if not self._access_token and self._refresh_token:
            await self.refresh_access_token()
            return

        if not self._access_token:
            raise BoschFlowAuthError("No access token available")

        if self._token_expires_at is None:
            return

        if (self._token_expires_at - time.time()) <= TOKEN_REFRESH_MARGIN_SECONDS:
            await self.refresh_access_token()

    async def get_bikes(self) -> list[dict[str, Any]]:
        """Return all bikes on the Bosch account."""
        response = await self._request_json("GET", ENDPOINT_BIKE_PROFILE)
        if not response:
            return []
        data = response.get("data")
        return data if isinstance(data, list) else []

    async def get_bike_profile(self, bike_id: str) -> dict[str, Any] | None:
        """Return the Bosch profile for one bike."""
        return await self._request_json("GET", f"{ENDPOINT_BIKE_PROFILE}/{bike_id}")

    async def get_state_of_charge(self, bike_id: str) -> dict[str, Any] | None:
        """Return live battery/state-of-charge data when available."""
        try:
            return await self._request_json("GET", f"{ENDPOINT_STATE_OF_CHARGE}/{bike_id}")
        except BoschFlowApiError as err:
            if err.status_code == 404:
                return None
            raise

    @property
    def access_token(self) -> str | None:
        """Return the current access token."""
        return self._access_token

    @property
    def refresh_token(self) -> str | None:
        """Return the current refresh token."""
        return self._refresh_token

    @property
    def token_expires_at(self) -> float | None:
        """Return the current token expiry timestamp."""
        return self._token_expires_at

    async def _token_request(self, data: dict[str, Any]) -> dict[str, Any]:
        """Perform a Bosch token endpoint request."""
        headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
        try:
            async with asyncio.timeout(DEFAULT_REQUEST_TIMEOUT_SECONDS):
                async with self._session.post(TOKEN_URL, data=data, headers=headers) as response:
                    payload = await response.text()
                    if response.status != 200:
                        raise BoschFlowAuthError(
                            f"Token request failed ({response.status}): {payload}",
                            status_code=response.status,
                        )

                    token_data = await response.json(content_type=None)
        except TimeoutError as err:
            raise BoschFlowAuthError("Timed out while contacting Bosch auth endpoint") from err
        except aiohttp.ClientError as err:
            raise BoschFlowAuthError(f"Failed to reach Bosch auth endpoint: {err}") from err

        self._update_tokens(token_data)
        return token_data

    async def _request_json(self, method: str, endpoint: str) -> dict[str, Any] | None:
        """Perform an authenticated Bosch API request."""
        await self.ensure_valid_token()
        response = await self._request_json_once(method, endpoint)
        if response.status == 401 and self._refresh_token:
            _LOGGER.debug("Bosch access token expired unexpectedly, refreshing and retrying")
            response.release()
            await self.refresh_access_token()
            response = await self._request_json_once(method, endpoint)

        if response.status == 404:
            response.release()
            return None

        if response.status == 401:
            response.release()
            raise BoschFlowAuthError("Bosch authentication failed", status_code=401)

        if response.status >= 400:
            body = await response.text()
            raise BoschFlowApiError(
                f"Bosch API request failed ({response.status}): {body}",
                status_code=response.status,
            )

        if response.content_length == 0:
            response.release()
            return {}

        return await response.json(content_type=None)

    async def _request_json_once(self, method: str, endpoint: str) -> aiohttp.ClientResponse:
        """Perform a single authenticated request and return the raw response."""
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
        }
        url = f"{PROFILE_API_BASE_URL}{endpoint}"

        try:
            async with asyncio.timeout(DEFAULT_REQUEST_TIMEOUT_SECONDS):
                response = await self._session.request(method, url, headers=headers)
                return response
        except TimeoutError as err:
            raise BoschFlowApiError("Timed out while contacting Bosch API") from err
        except aiohttp.ClientError as err:
            raise BoschFlowApiError(f"Failed to reach Bosch API: {err}") from err

    def _update_tokens(self, token_data: dict[str, Any]) -> None:
        """Store token updates and notify the config entry callback."""
        access_token = token_data["access_token"]
        refresh_token = token_data.get("refresh_token", self._refresh_token)
        expires_in = token_data.get("expires_in")
        expires_at = time.time() + float(expires_in) if expires_in is not None else None

        self._access_token = access_token
        self._refresh_token = refresh_token
        self._token_expires_at = expires_at

        if self._token_update_callback is not None:
            self._token_update_callback(
                BoschFlowTokens(
                    access_token=access_token,
                    refresh_token=refresh_token,
                    expires_at=expires_at,
                )
            )
