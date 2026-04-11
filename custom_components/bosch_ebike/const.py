"""Constants for the Bosch eBike Flow integration."""

DOMAIN = "bosch_ebike"

AUTH_URL = (
    "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/auth"
)
TOKEN_URL = (
    "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/token"
)
API_BASE_URL = "https://obc-rider-profile.prod.connected-biking.cloud"

CLIENT_ID = "one-bike-app"
REDIRECT_URI = "onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect"
SCOPE = "openid offline_access"

ENDPOINT_BIKE_PROFILE = "/v1/bike-profile"
ENDPOINT_STATE_OF_CHARGE = "/v1/state-of-charge"

DEFAULT_SCAN_INTERVAL = 300

CONF_BIKE_ID = "bike_id"
CONF_BIKE_NAME = "bike_name"
CONF_CODE = "code"
CONF_REFRESH_TOKEN = "refresh_token"
