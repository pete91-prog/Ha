# Bosch eBike Flow for Home Assistant

Unofficial Home Assistant custom integration for Bosch Smart System e-bikes that use
the Bosch Flow app.

## Features

- Manual Bosch Flow OAuth login flow using the same mobile-app client ID
- Cloud polling for bike profile, battery status, odometer, and diagnostics
- Optional live state-of-charge data when Bosch exposes it for your bike/account
- Entities for:
  - battery level
  - remaining energy
  - battery capacity
  - min/max reachable range
  - total distance
  - charge cycles
  - lifetime delivered energy
  - charging / charger-connected / lock / alarm binary sensors

## Installation

### HACS

1. Open HACS in Home Assistant.
2. Add this repository as a custom integration repository.
3. Install **Bosch eBike Flow**.
4. Restart Home Assistant.

### Manual

Copy `custom_components/bosch_ebike` into your Home Assistant `custom_components`
directory and restart Home Assistant.

## Configuration

1. In Home Assistant, go to **Settings -> Devices & Services -> Add Integration**.
2. Choose **Bosch eBike Flow**.
3. Copy the generated authorization URL into a desktop browser.
4. Log in with your Bosch Flow credentials.
5. When the redirect to `onebikeapp-ios://...` fails, copy the full redirect URL or
   just the `code=` value.
6. Paste it back into Home Assistant.
7. Select the bike to add if your account has multiple bikes.

## Notes

- This integration relies on unofficial Bosch Flow endpoints and may break if Bosch
  changes them.
- Live charging / reachable-range updates depend on what Bosch exposes for your bike
  and subscription level.
- This integration is for Bosch Flow / Smart System bikes, not older eBike Connect
  accounts.

## Disclaimer

This project is not affiliated with, endorsed by, or supported by Bosch.
