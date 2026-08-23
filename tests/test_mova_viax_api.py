"""Unit tests for MOVA ViAX cloud helpers."""

from __future__ import annotations

import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "custom_components" / "mova_viax"


def _load_package_module(name: str):
    """Load a package module without executing Home Assistant __init__."""
    package_name = "mova_viax"
    if package_name not in sys.modules:
        package = types.ModuleType(package_name)
        package.__path__ = [str(PACKAGE_DIR)]
        sys.modules[package_name] = package
    spec = importlib.util.spec_from_file_location(
        f"{package_name}.{name}", PACKAGE_DIR / f"{name}.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[f"{package_name}.{name}"] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


const = _load_package_module("const")
api = _load_package_module("api")

build_rlc_header = api.build_rlc_header
device_display_name = api.device_display_name
hash_password = api.hash_password
is_mower = api.is_mower
parse_device_snapshot = api.parse_device_snapshot
MODEL_NAMES = const.MODEL_NAMES
PIID_BATTERY = const.PIID_BATTERY
PIID_STATUS = const.PIID_STATUS
SIID_BATTERY = const.SIID_BATTERY
SIID_STATUS = const.SIID_STATUS
STATUS_CHARGING = const.STATUS_CHARGING
STATUS_MOWING = const.STATUS_MOWING
STATUS_STANDBY = const.STATUS_STANDBY


class PasswordAndHeaderTests(unittest.TestCase):
    def test_hash_password_is_salted_md5(self) -> None:
        digest = hash_password("secret")
        self.assertEqual(len(digest), 32)
        self.assertEqual(digest, hash_password("secret"))
        self.assertNotEqual(digest, hash_password("Secret"))

    def test_rlc_header_is_stable_hex(self) -> None:
        header = build_rlc_header("eu", "en", "DE")
        self.assertEqual(header, build_rlc_header("eu", "en", "DE"))
        self.assertTrue(all(char in "0123456789abcdef" for char in header))
        self.assertGreaterEqual(len(header), 32)
        self.assertNotEqual(header, build_rlc_header("us", "en", "US"))


class DeviceHelperTests(unittest.TestCase):
    def test_is_mower_filters_vacuums(self) -> None:
        self.assertTrue(is_mower({"model": "mova.mower.g2420b"}))
        self.assertTrue(is_mower({"model": "dreame.mower.g2422"}))
        self.assertFalse(is_mower({"model": "mova.vacuum.r2475t"}))
        self.assertFalse(is_mower({"model": "unknown"}))

    def test_display_name_prefers_custom_then_known_model(self) -> None:
        self.assertEqual(
            device_display_name({"customName": "Front lawn", "model": "mova.mower.g2420b"}),
            "Front lawn",
        )
        self.assertEqual(
            device_display_name({"did": "1", "model": "mova.mower.g2420b"}),
            MODEL_NAMES["mova.mower.g2420b"],
        )
        self.assertEqual(
            device_display_name({"did": "99", "model": "mova.mower.unknown"}),
            "mova.mower.unknown",
        )


class SnapshotParserTests(unittest.TestCase):
    def test_standard_miot_properties(self) -> None:
        payload = {
            "code": 0,
            "data": [
                {"siid": SIID_STATUS, "piid": PIID_STATUS, "value": STATUS_MOWING, "did": 1},
                {"siid": SIID_BATTERY, "piid": PIID_BATTERY, "value": 77, "did": 2},
                {"siid": SIID_BATTERY, "piid": 2, "value": 1, "did": 3},
            ],
        }
        snapshot = parse_device_snapshot(payload, "4179784056")
        self.assertEqual(snapshot["status"], STATUS_MOWING)
        self.assertEqual(snapshot["battery"], 77)
        self.assertTrue(snapshot["charging"])

    def test_viax_device_id_as_did(self) -> None:
        payload = {
            "code": 0,
            "data": [
                {"siid": SIID_STATUS, "piid": PIID_STATUS, "did": 4179784056, "value": STATUS_STANDBY},
                {"siid": SIID_BATTERY, "piid": PIID_BATTERY, "did": 4179784056, "value": 42},
            ],
        }
        snapshot = parse_device_snapshot(payload, "4179784056")
        self.assertEqual(snapshot["status"], STATUS_STANDBY)
        self.assertEqual(snapshot["battery"], 42)

    def test_v2_settings_blob(self) -> None:
        payload = {
            "code": 0,
            "data": {
                "SETTINGS.0": json.dumps(
                    {
                        "workStatus": STATUS_MOWING,
                        "batteryLevel": 61,
                        "chargingState": 0,
                        "firmware": "1.2.3",
                    }
                )
            },
        }
        snapshot = parse_device_snapshot(payload, "1")
        self.assertEqual(snapshot["status"], STATUS_MOWING)
        self.assertEqual(snapshot["battery"], 61)
        self.assertFalse(snapshot["charging"])
        self.assertEqual(snapshot["firmware"], "1.2.3")


class ActivityMappingTests(unittest.TestCase):
    def test_status_codes_are_distinct(self) -> None:
        self.assertNotEqual(STATUS_MOWING, STATUS_STANDBY)
        self.assertNotEqual(STATUS_MOWING, STATUS_CHARGING)
        self.assertIn(STATUS_STANDBY, {STATUS_STANDBY, STATUS_CHARGING})


if __name__ == "__main__":
    unittest.main()
