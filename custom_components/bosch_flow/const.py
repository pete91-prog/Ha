"""Constants for the Bosch Flow integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "bosch_flow"

# OAuth and API URLs (reverse engineered from Bosch Flow app traffic)
AUTH_URL = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/auth"
TOKEN_URL = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/token"
API_BASE_URL = "https://obc-rider-profile.prod.connected-biking.cloud"

# OAuth app metadata
CLIENT_ID = "one-bike-app"
REDIRECT_URI = "onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect"
SCOPE = "openid offline_access"

# API endpoints
ENDPOINT_BIKE_PROFILE = "/v1/bike-profile"
ENDPOINT_STATE_OF_CHARGE = "/v1/state-of-charge"

# Config keys
CONF_BIKE_ID = "bike_id"
CONF_BIKE_NAME = "bike_name"
CONF_REFRESH_TOKEN = "refresh_token"

# Polling cadence
DEFAULT_SCAN_INTERVAL = timedelta(minutes=5)
