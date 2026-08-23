"""Constants for the MOVA ViAX integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "mova_viax"

# Cloud app metadata shared by MOVAhome / Dreamehome.
PASSWORD_SALT: Final = "RAylYC%fmSKp7%Tq"
RLC_AES_KEY: Final = "EETjszu*XI5znHsI"
OAUTH_BASIC_AUTH: Final = "Basic ZHJlYW1lX2FwcHYxOkFQXmR2QHpAU1FZVnhOODg="
APP_USER_AGENT: Final = "Dart/3.2 (dart:io)"
APP_META: Final = "cv=i_829"

TENANT_MOVA: Final = "000002"
TENANT_DREAME: Final = "000000"

BRAND_MOVA: Final = "mova"
BRAND_DREAME: Final = "dreame"

IOT_PREFIX_MOVA: Final = "20000"
IOT_PREFIX_DREAME: Final = "10000"

DEFAULT_SCAN_INTERVAL = timedelta(seconds=60)

CONF_BRAND: Final = "brand"
CONF_REGION: Final = "region"
CONF_COUNTRY: Final = "country"
CONF_DEVICE_ID: Final = "device_id"
CONF_DEVICE_NAME: Final = "device_name"
CONF_DEVICE_MODEL: Final = "device_model"
CONF_REFRESH_TOKEN: Final = "refresh_token"
CONF_UID: Final = "uid"
CONF_TENANT_ID: Final = "tenant_id"
CONF_BIND_DOMAIN: Final = "bind_domain"
CONF_SCAN_INTERVAL: Final = "scan_interval"

REGIONS: Final[dict[str, dict[str, str]]] = {
    "eu": {"country": "DE", "lang": "en"},
    "us": {"country": "US", "lang": "en"},
    "cn": {"country": "CN", "lang": "zh"},
    "sg": {"country": "SG", "lang": "en"},
}

HOSTS: Final[dict[tuple[str, str], str]] = {
    (BRAND_MOVA, "eu"): "eu.iot.mova-tech.com",
    (BRAND_MOVA, "us"): "us.iot.mova-tech.com",
    (BRAND_MOVA, "cn"): "cn.iot.mova-tech.com",
    (BRAND_MOVA, "sg"): "sg.iot.mova-tech.com",
    (BRAND_DREAME, "eu"): "eu.iot.dreame.tech",
    (BRAND_DREAME, "us"): "us.iot.dreame.tech",
    (BRAND_DREAME, "cn"): "cn.iot.dreame.tech",
    (BRAND_DREAME, "sg"): "sg.iot.dreame.tech",
}

# Known MOVA ViAX / LiDAX and Dreame mower model codes.
MODEL_NAMES: Final[dict[str, str]] = {
    "mova.mower.g2420a": "MOVA ViAX 250",
    "mova.mower.g2420b": "MOVA ViAX 300",
    "mova.mower.g2420c": "MOVA ViAX 500",
    "mova.mower.g2421a": "MOVA ViAX 250",
    "mova.mower.g2421b": "MOVA ViAX 300",
    "mova.mower.g2528a": "MOVA LiDAX Ultra 800",
    "mova.mower.g2529a": "MOVA LiDAX Ultra 1000",
    "mova.mower.g2529d": "MOVA LiDAX Ultra 1200",
    "dreame.mower.g2422": "Dreame A2",
    "dreame.mower.g2541e": "Dreame A3 AWD Pro",
}

# Cloud work-status codes used by Dreame/MOVA mowers.
STATUS_MOWING: Final = 1
STATUS_STANDBY: Final = 2
STATUS_PAUSED: Final = 3
STATUS_RETURNING: Final = 5
STATUS_CHARGING: Final = 6
STATUS_MAPPING: Final = 11
STATUS_CHARGED: Final = 13
STATUS_UPDATING: Final = 14
STATUS_CHARGING_HOT: Final = 15
STATUS_CHARGING_COLD: Final = 16
STATUS_PAUSED_MAINTENANCE: Final = 75

STATUS_LABELS: Final[dict[int, str]] = {
    STATUS_MOWING: "mowing",
    STATUS_STANDBY: "standby",
    STATUS_PAUSED: "paused",
    STATUS_RETURNING: "returning",
    STATUS_CHARGING: "charging",
    STATUS_MAPPING: "mapping",
    STATUS_CHARGED: "charged",
    STATUS_UPDATING: "updating",
    STATUS_CHARGING_HOT: "charging_paused_hot",
    STATUS_CHARGING_COLD: "charging_paused_cold",
    STATUS_PAUSED_MAINTENANCE: "paused_maintenance",
}

# MiOT identifiers confirmed against MOVA/Dreame mower cloud traffic.
SIID_STATUS: Final = 2
PIID_STATUS: Final = 1
PIID_DEVICE_CODE: Final = 2
SIID_BATTERY: Final = 3
PIID_BATTERY: Final = 1
PIID_CHARGING: Final = 2
SIID_DEVICE: Final = 1
PIID_FIRMWARE: Final = 2

SIID_ACTION: Final = 5
AIID_START: Final = 1
AIID_STOP: Final = 2
AIID_DOCK: Final = 3
AIID_PAUSE: Final = 4
