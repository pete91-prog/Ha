"""Async Bosch eBike Flow API client."""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
import hashlib
import logging
import secrets
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse

import aiohttp
import async_timeout

from .const import (
    ACTIVITY_API_BASE_URL,
    ACTIVITIES_ENDPOINT,
    AUTH_URL,
    CLIENT_ID,
    PROFILE_API_BASE_URL,
    PROFILE_ENDPOINT_BIKE_PROFILE,
    PROFILE_ENDPOINT_BIKE_PROFILE_V2,
    PROFILE_ENDPOINT_STATE_OF_CHARGE,
    REDIRECT_URI,
    SCOPE,
    TOKEN_URL,
)
from .models import TokenSet

_LOGGER = logging.getLogger(__name__)


class BoschFlowApiError(Exception):
    """Base API error."""


class BoschFlowApiAuthError(BoschFlowApiError):
    """Authentication/token error."""


class BoschFlowApiClient:
    """Stateful API client that handles token refresh."""

    def __init__(self, session: aiohttp.ClientSession, token_data: dict[str, Any]) -> None:
        self._session = session
        self._token = TokenSet.from_dict(token_data)

    @property
    def token_set(self) -> TokenSet:
        """Return current token set."""
        return self._token

    async def get_bike_profile(self, bike_id: str) -> dict[str, Any]:
        """Return v2 bike profile."""
        await self._ensure_valid_access_token()
        return await self._request_json("GET", f"{PROFILE_ENDPOINT_BIKE_PROFILE_V2}/{bike_id}")

    async def get_state_of_charge(self, bike_id: str) -> dict[str, Any]:
        """Return state-of-charge payload; empty dict when bike is offline."""
        await self._ensure_valid_access_token()
        return await self._request_json("GET", f"{PROFILE_ENDPOINT_STATE_OF_CHARGE}/{bike_id}")

    async def get_recent_activities(self, bike_id: str, size: int = 20) -> list[dict[str, Any]]:
        """Return recent activities for selected bike."""
        await self._ensure_valid_access_token()
        payload = await self._request_json(
            "GET",
            f"{ACTIVITIES_ENDPOINT}?page=0&size={size}&sort=-startTime&include-polyline=false",
            base_url=ACTIVITY_API_BASE_URL,
        )
        entries: list[dict[str, Any]] = []
        for activity in payload.get("data", []):
            if activity.get("attributes", {}).get("bikeId") == bike_id:
                entries.append(activity)
        return entries

    async def get_latest_ride(self, bike_id: str) -> dict[str, Any]:
        """Return latest ride for selected bike."""
        rides = await self.get_recent_activities(bike_id=bike_id, size=1)
        return rides[0] if rides else {}

    async def _ensure_valid_access_token(self) -> None:
        now = datetime.now(tz=UTC)
        if not self._token.expires_soon(now=now, margin_seconds=30):
            return
        await self._refresh_access_token()

    async def _refresh_access_token(self) -> None:
        payload = {
            "grant_type": "refresh_token",
            "client_id": CLIENT_ID,
            "refresh_token": self._token.refresh_token,
        }
        token_json = await _post_token(self._session, payload)
        self._token = TokenSet.from_token_response(token_json, now=datetime.now(tz=UTC))

    async def _request_json(
        self,
        method: str,
        endpoint: str,
        base_url: str = PROFILE_API_BASE_URL,
    ) -> dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self._token.access_token}",
            "Content-Type": "application/json",
        }
        url = f"{base_url}{endpoint}"
        try:
            async with async_timeout.timeout(20):
                async with self._session.request(method, url, headers=headers) as response:
                    if response.status == 401:
                        await self._refresh_access_token()
                        headers["Authorization"] = f"Bearer {self._token.access_token}"
                        async with self._session.request(method, url, headers=headers) as retry:
                            if retry.status == 404:
                                return {}
                            if retry.status >= 400:
                                text = await retry.text()
                                raise BoschFlowApiError(
                                    f"{method} {endpoint} failed with {retry.status}: {text}"
                                )
                            return await retry.json()
                    if response.status == 404:
                        return {}
                    if response.status >= 400:
                        text = await response.text()
                        raise BoschFlowApiError(
                            f"{method} {endpoint} failed with {response.status}: {text}"
                        )
                    return await response.json()
        except aiohttp.ClientError as err:
            raise BoschFlowApiError(f"{method} {endpoint} request failed: {err}") from err


class BoschFlowApi:
    """Stateless helper used by config flow."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    @staticmethod
    def generate_pkce_pair() -> tuple[str, str]:
        """Generate PKCE verifier and challenge."""
        verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8").rstrip("=")
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("utf-8")).digest())
            .decode("utf-8")
            .rstrip("=")
        )
        return verifier, challenge

    @staticmethod
    def build_auth_url(code_challenge: str) -> str:
        """Build auth URL presented during setup."""
        state = base64.urlsafe_b64encode(secrets.token_bytes(24)).decode("utf-8").rstrip("=")
        nonce = base64.urlsafe_b64encode(secrets.token_bytes(24)).decode("utf-8").rstrip("=")
        query = urlencode(
            {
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
        )
        return f"{AUTH_URL}?{query}"

    async def exchange_code_for_token(self, authorization_code: str, code_verifier: str) -> TokenSet:
        """Exchange auth code for access/refresh token."""
        payload = {
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "code": authorization_code,
            "code_verifier": code_verifier,
            "redirect_uri": REDIRECT_URI,
        }
        token_json = await _post_token(self._session, payload)
        return TokenSet.from_token_response(token_json, now=datetime.now(tz=UTC))

    async def get_bikes(self, access_token: str) -> list[dict[str, Any]]:
        """Return bikes from v1 endpoint."""
        headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
        async with async_timeout.timeout(20):
            async with self._session.get(
                f"{PROFILE_API_BASE_URL}{PROFILE_ENDPOINT_BIKE_PROFILE}",
                headers=headers,
            ) as response:
                if response.status >= 400:
                    text = await response.text()
                    raise BoschFlowApiError(f"Bike list request failed with {response.status}: {text}")
                payload = await response.json()
                return payload.get("data", [])


async def _post_token(session: aiohttp.ClientSession, payload: dict[str, Any]) -> dict[str, Any]:
    """Call token endpoint and return JSON body."""
    headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
    try:
        async with async_timeout.timeout(20):
            async with session.post(TOKEN_URL, data=payload, headers=headers) as response:
                if response.status >= 400:
                    text = await response.text()
                    raise BoschFlowApiAuthError(
                        f"Token request failed with {response.status}: {text}"
                    )
                return await response.json()
    except aiohttp.ClientError as err:
        raise BoschFlowApiAuthError(f"Token request failed: {err}") from err


def extract_code_from_callback(value: str) -> str:
    """Extract OAuth code from either plain code or callback URL."""
    stripped = value.strip()
    if "://" not in stripped:
        if not stripped:
            raise ValueError("Empty OAuth code")
        return stripped
    parsed = urlparse(stripped)
    code = parse_qs(parsed.query).get("code", [None])[0]
    if not code:
        raise ValueError("Callback URL does not contain code")
    return code
