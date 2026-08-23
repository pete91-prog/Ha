# Home Assistant Custom Integrations

This repository contains Home Assistant custom integrations that can be installed from GitHub.

> These projects use reverse-engineered mobile app API calls and are not affiliated with Bosch, MOVA, or Dreame.

## Integrations

| Integration | Domain | Installs via HACS custom repository |
| --- | --- | --- |
| [MOVA ViAX](#mova-viax) | `mova_viax` | Copy the folder (HACS manages one integration per repo) |
| [Bosch Flow eBike](#bosch-flow-ebike) | `bosch_flow` | Yes — this is the integration HACS installs from this repo |

HACS only manages **one** integration per GitHub repository. Adding this repository in HACS installs **Bosch Flow eBike**. Install **MOVA ViAX** by copying `custom_components/mova_viax` into Home Assistant, then restart.

## MOVA ViAX

Custom Home Assistant integration for **MOVA ViAX** robotic lawn mowers (and other MOVAhome / Dreamehome mowers on the same cloud API).

### Features

- MOVAhome or Dreamehome login during setup
- Europe, North America, China, and Singapore cloud regions
- `lawn_mower` entity with start, pause, and return-to-dock
- Battery, status, firmware, charging, and error entities
- Handles ViAX cloud quirks (device-id-as-`did` and v2 `SETTINGS.0` payloads)
- Re-authentication if you change the MOVAhome password

Known models:

| Model | Cloud code |
| --- | --- |
| MOVA ViAX 250 | `mova.mower.g2420a` / `g2421a` |
| MOVA ViAX 300 | `mova.mower.g2420b` |
| MOVA ViAX 500 | `mova.mower.g2420c` |
| MOVA LiDAX Ultra 800/1000/1200 | `mova.mower.g2528a` / `g2529a` / `g2529d` |

Other `*.mower.*` devices on the same account are also offered during setup.

### Install MOVA ViAX

1. Copy `custom_components/mova_viax` into your Home Assistant config directory:
   - `<config>/custom_components/mova_viax`
2. Restart Home Assistant.
3. Go to **Settings → Devices & Services → Add Integration**.
4. Search for **MOVA ViAX**.
5. Sign in with your MOVAhome (or Dreamehome) email and password and choose the mower.

[![Open your Home Assistant instance and start setting up MOVA ViAX.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=mova_viax)

If login fails while the official app works, temporarily set an ASCII-only password in MOVAhome and try again. Special characters can hash differently between the app and this integration.

### Limitations

- Control and status go through the MOVA / Dreame cloud. There is no local API.
- Live maps are not included in this first version.
- Cloud behavior can change if MOVA updates MOVAhome.

## Bosch Flow eBike

Custom Home Assistant integration for Bosch Flow eBikes (Gen 4+ smart system).

### Features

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

### Configuration notes

Because Bosch uses an app redirect URI, initial authorization requires manual code extraction:

1. In the integration setup screen, copy the authorization URL.
2. Open that URL in a desktop browser and sign in to your Bosch Flow account.
3. The browser will fail on redirect to `onebikeapp-ios://...` (this is expected).
4. Copy the full failed redirect URL (or just the `code=...` value).
5. Paste it back into Home Assistant setup.

If multiple bikes are present, you will be prompted to choose one.

### Limitations

- Live state-of-charge and range values may be unavailable while the bike is offline.
- Lock status depends on what data Bosch currently exposes for your bike.
- API behavior may change if Bosch updates backend services.
