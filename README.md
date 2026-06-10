# Bosch Flow eBike Home Assistant Integration

Custom Home Assistant integration for Bosch Flow eBikes (Gen 4+ smart system).

> This project uses reverse-engineered mobile app API calls and is not affiliated with Bosch.

## Features

- OAuth login flow with manual authorization-code entry
- Select one bike from your Bosch account during setup
- Cloud polling every 5 minutes
- Sensors:
  - Battery level (%)
  - Remaining battery energy (Wh)
  - Total battery capacity (Wh)
  - Reachable range (km, when online)
  - Odometer (km)
  - Charge cycles
  - Lifetime energy delivered (kWh)
- Binary sensors:
  - Battery charging
  - Charger connected
  - Bike locked

## Node-RED Automations

Importable Node-RED automations for Home Assistant Supervised are available in
[`nodered/`](nodered/). The included flow can notify on low battery, charging
target reached, charger connection changes, and lock state changes.

## Installation

### One-click via HACS (recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=pete91-prog&repository=Ha&category=integration)

1. Click the button above.
2. Confirm adding this repository to HACS as an **Integration**.
3. Install **Bosch Flow eBike** from HACS.
4. Restart Home Assistant.
5. Go to **Settings → Devices & Services → Add Integration** and add **Bosch Flow eBike**.

### Manual install

1. Copy `custom_components/bosch_flow` into your Home Assistant config directory:
   - `<config>/custom_components/bosch_flow`
2. Restart Home Assistant.
3. Go to **Settings → Devices & Services → Add Integration**.
4. Search for **Bosch Flow eBike**.

## Configuration Notes

Because Bosch uses an app redirect URI, initial authorization requires manual code extraction:

1. In the integration setup screen, copy the authorization URL.
2. Open that URL in a desktop browser and sign in to your Bosch Flow account.
3. The browser will fail on redirect to `onebikeapp-ios://...` (this is expected).
4. Copy the full failed redirect URL (or just the `code=...` value).
5. Paste it back into Home Assistant setup.

If multiple bikes are present, you will be prompted to choose one.

## Limitations

- Live state-of-charge and range values may be unavailable while the bike is offline.
- Lock status depends on what data Bosch currently exposes for your bike.
- API behavior may change if Bosch updates backend services.
