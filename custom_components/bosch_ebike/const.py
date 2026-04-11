"""Constants for the Bosch eBike Flow integration."""
from typing import Final

DOMAIN: Final = "bosch_ebike"

# OAuth Configuration
AUTH_URL: Final = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/auth"
TOKEN_URL: Final = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/token"
CLIENT_ID: Final = "one-bike-app"
REDIRECT_URI: Final = "onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect"
SCOPE: Final = "openid offline_access"

# API base URLs
PROFILE_API_BASE_URL: Final = "https://obc-rider-profile.prod.connected-biking.cloud"
ACTIVITY_API_BASE_URL: Final = "https://obc-rider-activity.prod.connected-biking.cloud"
IN_APP_PURCHASE_API_BASE_URL: Final = "https://in-app-purchase.prod.connected-biking.cloud"

# API endpoints
ENDPOINT_BIKE_PROFILE: Final = "/v1/bike-profile"
ENDPOINT_BIKE_PROFILE_V2: Final = "/v2/bike-profile"
ENDPOINT_STATE_OF_CHARGE: Final = "/v1/state-of-charge"
ENDPOINT_ACTIVITIES: Final = "/v1/activity"
ENDPOINT_SUBSCRIPTION_STATUS: Final = "/v1/subscription/status"

# Update intervals (minutes)
DEFAULT_SCAN_INTERVAL: Final = 5
MIN_SCAN_INTERVAL: Final = 1

# Config entry keys
CONF_BIKE_ID: Final = "bike_id"
CONF_BIKE_NAME: Final = "bike_name"
CONF_REFRESH_TOKEN: Final = "refresh_token"
CONF_EXPIRES_AT: Final = "expires_at"
CONF_EXPIRES_IN: Final = "expires_in"
CONF_TOKEN: Final = "token"

# Data keys
KEY_PROFILE: Final = "profile"
KEY_SOC: Final = "soc"
KEY_COORDINATOR: Final = "coordinator"

# Assist modes for range sensors
ASSIST_MODES: Final = ["eco", "tour", "sport", "turbo"]
