"""Unit tests for Bosch eBike Flow pure data helpers."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


def _load_model_module():
    module_path = Path(__file__).resolve().parents[1] / "custom_components" / "bosch_ebike" / "model.py"
    spec = importlib.util.spec_from_file_location("bosch_ebike_model", module_path)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


MODEL = _load_model_module()
build_bike_name = MODEL.build_bike_name
charge_cycle_attributes = MODEL.charge_cycle_attributes
combine_bike_data = MODEL.combine_bike_data
extract_authorization_code = MODEL.extract_authorization_code


class BoschFlowModelTests(unittest.TestCase):
    """Test pure Bosch payload parsing helpers."""

    def test_build_bike_name_prefers_drive_unit(self) -> None:
        bike = {
            "attributes": {
                "brandName": "Cube",
                "driveUnit": {"productName": "Performance Line CX"},
                "frameNumber": "ABC123456",
            }
        }

        self.assertEqual(build_bike_name(bike), "Cube (Performance Line CX)")

    def test_build_bike_name_falls_back_to_frame_suffix(self) -> None:
        bike = {"attributes": {"brandName": "Trek", "frameNumber": "FRAME9999"}}
        self.assertEqual(build_bike_name(bike), "Trek (...9999)")

    def test_extract_authorization_code_accepts_redirect_url(self) -> None:
        redirect_url = (
            "onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect"
            "?state=abc&session_state=def&code=test-code-123"
        )
        self.assertEqual(extract_authorization_code(redirect_url), "test-code-123")

    def test_extract_authorization_code_accepts_raw_code(self) -> None:
        self.assertEqual(extract_authorization_code("raw-code"), "raw-code")
        self.assertIsNone(extract_authorization_code("  "))

    def test_combine_bike_data_handles_missing_optional_objects(self) -> None:
        profile_data = {
            "data": {
                "id": "bike-1",
                "attributes": {
                    "brandName": "Riese & Muller",
                    "frameNumber": "RM123456",
                    "batteries": [
                        {
                            "batteryLevel": 75,
                            "remainingEnergy": 400,
                            "totalEnergy": 625,
                            "isCharging": False,
                            "isChargerConnected": False,
                            "numberOfFullChargeCycles": None,
                        }
                    ],
                    "driveUnit": {
                        "totalDistanceTraveled": 12345,
                        "productName": "Performance Line CX",
                        "lock": None,
                    },
                    "connectedModule": None,
                    "remoteControl": None,
                },
            }
        }

        combined = combine_bike_data(profile_data, None)

        self.assertEqual(combined["battery"]["level_percent"], 75)
        self.assertEqual(combined["bike"]["total_distance_km"], 12.35)
        self.assertIsNone(combined["bike"]["alarm_enabled"])
        self.assertIsNone(combined["bike"]["is_locked"])
        self.assertIsNone(combined["battery"]["charge_cycles_total"])

    def test_combine_bike_data_prefers_live_state_of_charge(self) -> None:
        profile_data = {
            "data": {
                "id": "bike-2",
                "attributes": {
                    "brandName": "Cube",
                    "batteries": [
                        {
                            "batteryLevel": 40,
                            "remainingEnergy": 200,
                            "totalEnergy": 625,
                            "isCharging": False,
                            "isChargerConnected": False,
                            "numberOfFullChargeCycles": {"total": 10, "onBike": 7, "offBike": 3},
                            "deliveredWhOverLifetime": 15250,
                        }
                    ],
                    "driveUnit": {
                        "totalDistanceTraveled": 1000,
                        "driveUnitAssistModes": [
                            {"reachableRange": 70},
                            {"reachableRange": 50},
                            {"reachableRange": 25}
                        ],
                    },
                },
            }
        }
        soc_data = {
            "stateOfCharge": 55,
            "remainingEnergyForRider": 330,
            "chargingActive": True,
            "chargerConnected": True,
            "reachableRange": [80, 60, 40, 30],
            "odometer": 54321,
            "stateOfChargeLatestUpdate": "2026-04-11T12:30:00Z",
        }

        combined = combine_bike_data(profile_data, soc_data)

        self.assertTrue(combined["live_data_available"])
        self.assertEqual(combined["battery"]["level_percent"], 55)
        self.assertEqual(combined["battery"]["remaining_wh"], 330)
        self.assertTrue(combined["battery"]["is_charging"])
        self.assertTrue(combined["battery"]["is_charger_connected"])
        self.assertEqual(combined["battery"]["max_reachable_range_km"], 80.0)
        self.assertEqual(combined["battery"]["min_reachable_range_km"], 30.0)
        self.assertEqual(combined["bike"]["total_distance_km"], 54.32)
        self.assertEqual(charge_cycle_attributes(combined), {"on_bike": 7, "off_bike": 3})
        self.assertIsNotNone(combined["last_update"])


if __name__ == "__main__":
    unittest.main()
