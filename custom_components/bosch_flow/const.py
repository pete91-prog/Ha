"""Constants for Bosch eBike Flow (Connected Biking) integration."""

from typing import Final

DOMAIN: Final = "bosch_flow"

AUTH_URL: Final = (
    "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/auth"
)
TOKEN_URL: Final = (
    "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/token"
)

CLIENT_ID: Final = "one-bike-app"
REDIRECT_URI: Final = "onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect"
SCOPE: Final = "openid offline_access"

PROFILE_API_BASE_URL: Final = "https://obc-rider-profile.prod.connected-biking.cloud"
PROFILE_ENDPOINT_BIKE_PROFILE: Final = "/v1/bike-profile"
PROFILE_ENDPOINT_BIKE_PROFILE_V2: Final = "/v2/bike-profile"
PROFILE_ENDPOINT_STATE_OF_CHARGE: Final = "/v1/state-of-charge"

IN_APP_PURCHASE_API_BASE_URL: Final = (
    "https://in-app-purchase.prod.connected-biking.cloud"
)
IN_APP_PURCHASE_ENDPOINT_STATE: Final = "/v1/subscription/status"

BIKEPASS_API_BASE_URL: Final = "https://bike-pass.prod.connected-biking.cloud"
BIKEPASS_ENDPOINT_PASSES: Final = "/v1/bike-passes"

DEFAULT_SCAN_INTERVAL_MIN: Final = 5
MIN_SCAN_INTERVAL_MIN: Final = 1

CONF_BIKE_ID: Final = "bike_id"
CONF_BIKE_NAME: Final = "bike_name"
CONF_BIKE_PASS: Final = "bike_pass"

OAUTH_TOKEN_KEY: Final = "token"

CONFIG_VERSION: Final = 1
CONFIG_MINOR_VERSION: Final = 0

KEY_PROFILE: Final = "profile"
KEY_SOC: Final = "soc"
