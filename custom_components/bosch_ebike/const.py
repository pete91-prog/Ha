"""Constants for the Bosch eBike Flow integration."""

from __future__ import annotations

DOMAIN = "bosch_ebike"
MANUFACTURER = "Bosch eBike Systems"

# Bosch Flow mobile-app OAuth endpoints.
AUTH_URL = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/auth"
TOKEN_URL = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/token"
CLIENT_ID = "one-bike-app"
REDIRECT_URI = "onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect"
SCOPE = "openid offline_access"

# Reverse-engineered Bosch Flow profile endpoints.
PROFILE_API_BASE_URL = "https://obc-rider-profile.prod.connected-biking.cloud"
ENDPOINT_BIKE_PROFILE = "/v1/bike-profile"
ENDPOINT_STATE_OF_CHARGE = "/v1/state-of-charge"

# Integration defaults.
DEFAULT_UPDATE_INTERVAL_MINUTES = 5
TOKEN_REFRESH_MARGIN_SECONDS = 600
DEFAULT_REQUEST_TIMEOUT_SECONDS = 15

# Config entry keys.
CONF_BIKE_ID = "bike_id"
CONF_BIKE_NAME = "bike_name"
CONF_CODE_INPUT = "code_input"
CONF_REFRESH_TOKEN = "refresh_token"
CONF_TOKEN_EXPIRES_AT = "token_expires_at"
