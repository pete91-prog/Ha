"""Constants for the Bosch eBike Flow integration."""
from typing import Final

DOMAIN: Final = "bosch_ebike"

# ---------------------------------------------------------------------------
# OAuth2 / Auth
# ---------------------------------------------------------------------------
AUTH_URL: Final = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/auth"
TOKEN_URL: Final = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/token"
CLIENT_ID: Final = "one-bike-app"
REDIRECT_URI: Final = "onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect"
SCOPE: Final = "openid offline_access"

# ---------------------------------------------------------------------------
# API base URLs & endpoints
# ---------------------------------------------------------------------------
PROFILE_API_BASE: Final = "https://obc-rider-profile.prod.connected-biking.cloud"
ACTIVITY_API_BASE: Final = "https://obc-rider-activity.prod.connected-biking.cloud"

ENDPOINT_BIKE_PROFILE: Final = "/v1/bike-profile"
ENDPOINT_STATE_OF_CHARGE: Final = "/v1/state-of-charge"
ENDPOINT_ACTIVITIES: Final = "/v1/activity"

# ---------------------------------------------------------------------------
# Timing
# ---------------------------------------------------------------------------
DEFAULT_SCAN_INTERVAL_MIN: Final = 5
TOKEN_REFRESH_BUFFER_SEC: Final = 600  # refresh 10 min before expiry

# ---------------------------------------------------------------------------
# Config entry keys
# ---------------------------------------------------------------------------
CONF_BIKE_ID: Final = "bike_id"
CONF_BIKE_NAME: Final = "bike_name"
CONF_REFRESH_TOKEN: Final = "refresh_token"
CONF_CODE: Final = "code"
