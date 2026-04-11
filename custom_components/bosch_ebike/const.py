"""Constants for the Bosch eBike Flow integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "bosch_ebike"

AUTH_URL: Final = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/auth"
TOKEN_URL: Final = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/token"
PROFILE_API_BASE_URL: Final = "https://obc-rider-profile.prod.connected-biking.cloud"

CLIENT_ID: Final = "one-bike-app"
REDIRECT_URI: Final = "onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect"
SCOPE: Final = "openid offline_access"

ENDPOINT_BIKE_PROFILE: Final = "/v1/bike-profile"
ENDPOINT_STATE_OF_CHARGE: Final = "/v1/state-of-charge"

CONF_BIKE_ID: Final = "bike_id"
CONF_BIKE_NAME: Final = "bike_name"
CONF_TOKEN: Final = "token"
CONF_CODE: Final = "code"
CONF_CODE_VERIFIER: Final = "code_verifier"

CONF_SCAN_INTERVAL_MINUTES: Final = "scan_interval_minutes"

TOKEN_EXPIRES_AT: Final = "expires_at"
TOKEN_EXPIRES_IN: Final = "expires_in"
TOKEN_REFRESH_EXPIRES_AT: Final = "refresh_expires_at"
TOKEN_REFRESH_EXPIRES_IN: Final = "refresh_expires_in"

DEFAULT_SCAN_INTERVAL: Final = 5
MIN_SCAN_INTERVAL: Final = 1

CONFIG_VERSION: Final = 1
CONFIG_MINOR_VERSION: Final = 0

RUNTIME_COORDINATOR: Final = "coordinator"
RUNTIME_OPTIONS: Final = "options"

ATTR_PROFILE: Final = "profile"
ATTR_SOC: Final = "soc"
