"""Constants for the Bosch eBike Flow integration."""
from typing import Final

DOMAIN: Final = "bosch_ebike_flow"

# OAuth / Auth endpoints
AUTH_URL: Final = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/auth"
TOKEN_URL: Final = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/token"

CLIENT_ID: Final = "one-bike-app"
REDIRECT_URI: Final = "onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect"
SCOPE: Final = "openid offline_access"

# Rider-profile API
PROFILE_API_BASE_URL: Final = "https://obc-rider-profile.prod.connected-biking.cloud"
ENDPOINT_PROFILE: Final = "/v1/profile"
ENDPOINT_BIKE_PROFILE: Final = "/v1/bike-profile"
ENDPOINT_BIKE_PROFILE_V2: Final = "/v2/bike-profile"
ENDPOINT_STATE_OF_CHARGE: Final = "/v1/state-of-charge"

# Activity / trip API
ACTIVITY_API_BASE_URL: Final = "https://obc-rider-activity.prod.connected-biking.cloud"
ENDPOINT_ACTIVITIES: Final = "/v1/activity"

# Subscription API
IN_APP_PURCHASE_API_BASE_URL: Final = "https://in-app-purchase.prod.connected-biking.cloud"
ENDPOINT_SUBSCRIPTION_STATUS: Final = "/v1/subscription/status"

# Bike-pass API
BIKEPASS_API_BASE_URL: Final = "https://bike-pass.prod.connected-biking.cloud"
ENDPOINT_BIKE_PASSES: Final = "/v1/bike-passes"

# Update / token timing
DEFAULT_SCAN_INTERVAL: Final = 5       # minutes
MIN_SCAN_INTERVAL: Final = 1           # minutes
TOKEN_REFRESH_BUFFER_SECONDS: Final = 600  # refresh 10 min before expiry

# Config entry keys
CONF_BIKE_ID: Final = "bike_id"
CONF_BIKE_NAME: Final = "bike_name"
CONF_REFRESH_TOKEN: Final = "refresh_token"
CONF_EXPIRES_AT: Final = "expires_at"
CONF_REFRESH_EXPIRES_AT: Final = "refresh_expires_at"

# Internal flow context keys
CTX_CODE_VERIFIER: Final = "code_verifier"
CTX_CODE_CHALLENGE: Final = "code_challenge"
CTX_ACCESS_TOKEN: Final = "access_token"
CTX_REFRESH_TOKEN: Final = "refresh_token"

CONFIG_VERSION: Final = 1
CONFIG_MINOR_VERSION: Final = 1

# Assist / riding modes returned in reachableRange array
ASSIST_MODES: Final = ["eco", "tour", "sport", "turbo"]
