"""Constants for Bosch eBike Flow integration."""

from typing import Final

DOMAIN: Final = "bosch_ebike_flow"
PLATFORMS: Final = ("sensor", "binary_sensor")

CONF_AUTH_CALLBACK_URL: Final = "authorization_code_or_url"
CONF_BIKE_ID: Final = "bike_id"
CONF_BIKE_NAME: Final = "bike_name"
CONF_SCAN_INTERVAL_MINUTES: Final = "scan_interval_minutes"
CONF_TOKEN: Final = "token"

CONFIG_VERSION: Final = 1
CONFIG_MINOR_VERSION: Final = 0

AUTH_URL: Final = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/auth"
TOKEN_URL: Final = "https://p9.authz.bosch.com/auth/realms/obc/protocol/openid-connect/token"
CLIENT_ID: Final = "one-bike-app"
REDIRECT_URI: Final = "onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect"
SCOPE: Final = "openid offline_access"

PROFILE_API_BASE_URL: Final = "https://obc-rider-profile.prod.connected-biking.cloud"
PROFILE_ENDPOINT_BIKE_PROFILE: Final = "/v1/bike-profile"
PROFILE_ENDPOINT_BIKE_PROFILE_V2: Final = "/v2/bike-profile"
PROFILE_ENDPOINT_STATE_OF_CHARGE: Final = "/v1/state-of-charge"

ACTIVITY_API_BASE_URL: Final = "https://obc-rider-activity.prod.connected-biking.cloud"
ACTIVITIES_ENDPOINT: Final = "/v1/activity"

DEFAULT_SCAN_INTERVAL_MINUTES: Final = 5
MIN_SCAN_INTERVAL_MINUTES: Final = 1
