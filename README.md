# Bosch eBike Flow — Home Assistant Integration

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![HA Version](https://img.shields.io/badge/Home%20Assistant-2025.1%2B-blue.svg)](https://www.home-assistant.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Monitor your Bosch eBike (Gen 4+) directly from Home Assistant.  
Track battery state, charging status, range estimates per riding mode, odometer, and component firmware — all via the Bosch eBike Flow cloud API.

---

## Requirements

| Requirement | Details |
|---|---|
| **Bosch Gen 4+ eBike** | Performance Line CX / Performance Line / Cargo Line Gen 4 or newer |
| **Bosch ConnectModule** | Required hardware (~€100–150, sold separately) |
| **Bosch eBike Flow+** | Subscription (~€30–50/year) for cloud connectivity |
| **Bosch eBike Flow app** | Installed and working on your phone |
| **Home Assistant** | 2025.1.0 or newer |

> **Does not work with Gen 3 or older (eBike Connect app) systems.**

---

## Features

### Sensors

| Entity | Description |
|---|---|
| Battery Level | State of charge in % |
| Battery Remaining Energy | Available energy (Wh) |
| Battery Capacity | Total battery capacity (Wh) |
| Reachable Range (Eco/Tour/Sport/Turbo) | Estimated range per riding mode (km) — live only |
| Total Distance | Lifetime odometer (km) |
| Charge Cycles | Total full charge cycles |
| Lifetime Energy Delivered | Total energy through the battery (kWh) |
| Drive Unit / Battery / ConnectModule Firmware | Software versions (diagnostic) |

### Binary Sensors

| Entity | Description |
|---|---|
| Battery Charging | Is the battery actively charging? |
| Live Data Available | Is the ConnectModule online and sending live data? |
| Charger Connected | Is a charger plugged in? *(unreliable — disabled by default)* |
| Lock Enabled | Bike lock state *(disabled by default)* |
| Alarm Enabled | Alarm feature state *(disabled by default)* |

### Update behaviour

The ConnectModule pushes data to the Bosch cloud when:
- The bike is **charging**
- The bike is **powered on**
- The bike's **alarm is triggered**

When the bike is off and unplugged the module sleeps. Sensors reflect the last known state until the next wake event.

---

## Installation

### Option A — HACS (recommended)

1. Open **HACS** → **Integrations** → ⋮ → **Custom repositories**
2. Add `https://github.com/your-org/bosch-ebike-flow-ha` as an **Integration**
3. Search for **Bosch eBike Flow** and click **Download**
4. Restart Home Assistant

### Option B — Manual

1. Copy `custom_components/bosch_ebike_flow/` into your HA `custom_components/` directory
2. Restart Home Assistant

---

## Setup

> **You must use a desktop or laptop browser for the initial OAuth2 login.**  
> Opening the link on a phone will launch the Bosch app instead of showing the code.

1. Go to **Settings → Devices & Services → Add Integration** and search for **Bosch eBike Flow**
2. A long authorisation URL will be shown — **copy** it
3. Open a **new browser tab** on your computer and paste the URL
4. Log in with your Bosch eBike Flow credentials
5. The browser will try to redirect to `onebikeapp-ios://...` and fail — this is expected
6. Open developer tools (`F12`) → **Network** tab
7. Find the failed `onebikeapp-ios://...` request and copy the `code=…` value from its URL
8. Paste the code (or the full redirect URL) back into the Home Assistant dialog
9. Select your bike if you have multiple

---

## Example Automations

### Stop charging at 80 % (preserve battery health)

```yaml
automation:
  - alias: "eBike: Stop charging at 80%"
    trigger:
      - platform: numeric_state
        entity_id: sensor.my_ebike_battery_level
        above: 80
    condition:
      - condition: state
        entity_id: binary_sensor.my_ebike_battery_charging
        state: "on"
    action:
      - service: switch.turn_off
        target:
          entity_id: switch.ebike_charger_plug
      - service: notify.mobile_app_my_phone
        data:
          title: "eBike charging paused"
          message: "Battery at {{ states('sensor.my_ebike_battery_level') }}%"
```

### Notify when fully charged

```yaml
automation:
  - alias: "eBike: Notify when fully charged"
    trigger:
      - platform: numeric_state
        entity_id: sensor.my_ebike_battery_level
        above: 99
    action:
      - service: notify.mobile_app_my_phone
        data:
          title: "eBike ready!"
          message: "Charged to {{ states('sensor.my_ebike_battery_level') }}%"
```

### Dashboard card

```yaml
type: entities
title: eBike Status
entities:
  - entity: sensor.my_ebike_battery_level
  - entity: sensor.my_ebike_battery_remaining_energy
  - entity: binary_sensor.my_ebike_battery_charging
  - entity: sensor.my_ebike_reachable_range_eco
  - entity: sensor.my_ebike_total_distance
  - entity: sensor.my_ebike_charge_cycles
  - entity: binary_sensor.my_ebike_live_data_available
```

---

## Troubleshooting

**Sensors show "Unavailable"**  
Power on your bike or plug it in to trigger a ConnectModule update, then wait up to 5 minutes.

**OAuth login fails**  
Make sure you're using the Bosch eBike Flow app credentials (not Bosch ID for other products). Only Gen 4+ bikes with a ConnectModule and an active Flow+ subscription will work.

**Range sensors are unavailable**  
Range data is only provided when the ConnectModule is live (bike is on or charging).

**Enable debug logging**

```yaml
# configuration.yaml
logger:
  default: warning
  logs:
    custom_components.bosch_ebike_flow: debug
```

---

## Disclaimer

This is an **unofficial** integration and is **not affiliated with, endorsed by, or supported by Bosch eBike Systems GmbH**.  
It uses a reverse-engineered API. Use at your own risk.

## License

MIT — see [LICENSE](LICENSE).
