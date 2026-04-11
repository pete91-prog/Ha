# Home Assistant Bosch eBike Flow Integration

Custom integration for Home Assistant that connects to the Bosch eBike Flow cloud API (smart system / Generation 4+) and exposes bike telemetry as entities.

## Features

- OAuth2 + PKCE authentication flow for Bosch eBike Flow accounts
- Bike auto-discovery and selection during setup
- Battery, range, odometer, and diagnostic sensors
- Charging and related binary sensors
- Polling-based updates from Bosch cloud endpoints

## Installation

### Option 1: Manual

1. Copy `custom_components/bosch_ebike` into your Home Assistant config directory:
   - `<config>/custom_components/bosch_ebike`
2. Restart Home Assistant.
3. Go to **Settings → Devices & Services → Add Integration**.
4. Search for **Bosch eBike Flow**.

### Option 2: HACS (Custom Repository)

1. In HACS, add this repository as a custom integration repository.
2. Install **Bosch eBike Flow**.
3. Restart Home Assistant.
4. Add the integration from **Settings → Devices & Services**.

## Configuration Notes

- This integration is for Bosch eBikes on the smart system (Flow app).
- During setup, Home Assistant shows an authorization URL.
- Open the URL in a desktop browser, sign in, and copy the redirect URL/code back into Home Assistant.
- If you own multiple bikes on the same account, the config flow lets you choose which bike to add.

## Entities

The integration creates multiple sensors and binary sensors including:

- Battery level and energy
- Reachable range (min/max)
- Odometer / total distance
- Charge cycle counters
- Firmware/diagnostic version sensors
- Charging state indicators
