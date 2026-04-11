# Bosch eBike Flow Integration for Home Assistant

Monitor your Bosch eBike directly from Home Assistant. Track battery level, charging status, range estimates, odometer, and more — all through the Bosch eBike Flow cloud API.

## Requirements

- A **Bosch eBike with the Smart System** (Generation 4 or newer)
- The **Bosch eBike Flow** app installed, configured, and working
- A **Home Assistant** instance (2024.1.0 or newer)
- An internet connection (cloud-polling integration)

> **Note:** A ConnectModule is *not* required for basic functionality. The integration works with data synced by the eBike Flow app. If you *do* have a ConnectModule, you'll get live state-of-charge data including range estimates.

## Features

### Sensors

| Sensor | Unit | Description |
|---|---|---|
| Battery Level | % | Current battery charge percentage |
| Battery Remaining Energy | Wh | Remaining energy in the battery |
| Battery Capacity | Wh | Total battery capacity |
| Range (Eco) | km | Estimated range in Eco mode |
| Range (Turbo) | km | Estimated range in Turbo mode |
| Total Distance | km | Lifetime odometer reading |
| Charge Cycles | — | Total full charge cycles |
| Lifetime Energy Delivered | kWh | Total energy delivered over battery lifetime |

### Binary Sensors

| Sensor | Description |
|---|---|
| Battery Charging | Whether the battery is currently charging |
| Charger Connected | Whether a charger is plugged in |
| Lock Enabled | Whether the eBike lock is engaged |
| Alarm Enabled | Whether the alarm feature is active |

### Diagnostic Sensors (disabled by default)

- Drive Unit Software Version
- Battery Software Version
- ConnectModule Software Version
- Remote Control Software Version

## Installation

### Via HACS (Recommended)

1. Open HACS in Home Assistant
2. Click the three-dot menu in the top right
3. Select **Custom repositories**
4. Add the URL of this repository and select category **Integration**
5. Click **Add**
6. Search for "Bosch eBike Flow" in HACS and click **Download**
7. Restart Home Assistant

### Manual Installation

1. Copy the `custom_components/bosch_ebike` folder into your Home Assistant `config/custom_components/` directory
2. Restart Home Assistant

## Configuration

### OAuth Setup

> **Important:** You **must** use a desktop or laptop browser for the initial setup. Mobile browsers will redirect to the eBike Flow app instead of showing the authorization code.

1. Go to **Settings > Devices & Services** in Home Assistant
2. Click **+ Add Integration** and search for **Bosch eBike Flow**
3. Copy the authorization URL shown and open it in a **new browser tab**
4. Log in with your **Bosch eBike Flow** app credentials
5. After login, the browser will try to redirect to a custom URL scheme and fail — **this is expected**
6. Open **Developer Tools** (F12) and go to the **Network** tab
7. Find the failed request starting with `onebikeapp-ios`
8. Copy the `code` parameter value from that URL
9. Paste the code back into the Home Assistant setup dialog
10. If you have multiple bikes, select the one you want to add

### How It Works

The integration authenticates with the Bosch eBike Flow cloud using OAuth2 with PKCE. It then polls the API every **5 minutes** for updated bike data. Tokens are automatically refreshed before they expire.

The Bosch cloud receives data in two ways:
- **eBike Flow app sync** — happens when the app connects to the bike via Bluetooth
- **ConnectModule** — if equipped, sends periodic updates over cellular (every ~5 minutes when the bike is on or charging)

### Sensor Update Behavior

- Battery and odometer data update whenever the bike syncs with the cloud
- Range estimates are only available when the ConnectModule provides live state-of-charge data
- The charger-connected sensor may be unreliable: the ConnectModule stops reporting when the bike powers off after unplugging

## Troubleshooting

| Problem | Solution |
|---|---|
| "No eBikes found" | Make sure your bike is registered in the eBike Flow app and has synced at least once |
| Auth code doesn't work | Ensure you copied only the `code=` value, not the full URL. Try again with a fresh authorization URL |
| Sensors show "Unknown" | The bike may not have synced recently. Ride the bike or connect the Flow app to trigger a sync |
| Range sensors unavailable | Range data requires a ConnectModule with an active connection |

## Credits

This integration is based on the reverse-engineered Bosch eBike Flow API. Thanks to the community efforts by [Phil-Barker](https://github.com/Phil-Barker/hass-bosch-ebike) and [marq24](https://github.com/marq24/ha-bosch-ebike-flow) whose work informed this implementation.

## License

MIT
