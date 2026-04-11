# Bosch eBike Flow for Home Assistant

Unofficial Home Assistant custom integration for Bosch Smart System e-bikes that use the **Bosch Flow** app.

This integration polls Bosch's cloud profile endpoints and, when available, the live state-of-charge endpoint to expose your bike in Home Assistant.

## Features

- Manual Bosch Flow / SingleKey ID authentication
- One config entry per bike
- Battery level, remaining energy, capacity, and charge cycles
- Odometer and estimated range sensors
- Charging and live-data binary sensors
- Manual refresh button entity
- HACS-compatible repository layout

## Current limitations

- Bosch does not provide a public end-user API for Flow, so this integration relies on reverse-engineered endpoints.
- Initial setup is manual because Bosch expects a mobile-app redirect URI.
- Live battery state depends on Bosch cloud availability and may be missing when the bike is offline or asleep.
- Charger-connected, lock, and alarm data may be incomplete depending on the bike, subscription, and Bosch backend behavior.
- No control endpoints are implemented yet; this is currently a read-only integration.

## Installation

### Option 1: HACS

1. Open HACS in Home Assistant.
2. Add this repository as a **Custom repository**.
3. Choose **Integration** as the category.
4. Install **Bosch eBike Flow**.
5. Restart Home Assistant.

### Option 2: Manual

Copy `custom_components/bosch_ebike` into your Home Assistant configuration directory under:

```text
config/custom_components/bosch_ebike
```

Then restart Home Assistant.

## Configuration

1. In Home Assistant go to **Settings -> Devices & Services**.
2. Click **Add Integration** and select **Bosch eBike Flow**.
3. Copy the authorization URL shown by Home Assistant into a **desktop browser**.
4. Sign in with the same account you use in the Bosch Flow app.
5. After Bosch tries to redirect back to the mobile-app URI, copy either:
   - the full redirected URL, or
   - just the value of the `code` query parameter
6. Paste that into Home Assistant.
7. If your account has multiple bikes, select the one you want to add.

## Exposed entities

### Sensors

- Battery level
- Battery remaining energy
- Battery capacity
- Maximum range
- Minimum range
- Odometer
- Charge cycles
- Lifetime energy delivered
- Last update
- Optional diagnostic software-version sensors

### Binary sensors

- Battery charging
- Charger connected
- Live data available
- Optional lock/alarm sensors

### Buttons

- Refresh data

## Development notes

- The integration targets Bosch Flow bikes using the Smart System.
- Auth uses Bosch's mobile OAuth client (`one-bike-app`) with PKCE.
- Runtime refreshes update stored Bosch tokens in the Home Assistant config entry.

## Disclaimer

This project is unofficial and is not affiliated with, endorsed by, or supported by Bosch eBike Systems.
