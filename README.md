# Bosch eBike Flow Integration for Home Assistant

A Home Assistant custom integration for Bosch eBikes using the **eBike Flow** app (Generation 4 and newer). Monitor battery level, charging status, range estimates, odometer, and more directly from Home Assistant.

## Features

### Sensors
- **Battery Level** — Current battery percentage
- **Battery Remaining Energy** — Remaining energy in Wh
- **Battery Capacity** — Total battery capacity in Wh
- **Reachable Range (Max/Min)** — Estimated range per assist mode
- **Total Distance** — Odometer reading in km
- **Charge Cycles** — Total full charge cycles
- **Lifetime Energy Delivered** — Total energy delivered in kWh
- **Software Versions** — Drive unit, battery, and ConnectModule firmware (diagnostic)

### Binary Sensors
- **Battery Charging** — Whether the battery is currently charging
- **Charger Connected** — Whether a charger is plugged in
- **Lock** — eBike Lock status
- **Alarm** — Alarm feature status

### Smart Features
- Cloud-based polling (default: every 5 minutes, configurable)
- OAuth2 authentication with Bosch eBike Flow
- Automatic token refresh
- Multi-bike support

## Requirements

### Compatible Bikes
This integration **only works with Generation 4 (or newer) Bosch eBike systems** that use the **eBike Flow** app. It will **not** work with older bikes using the Bosch eBike Connect app.

Compatible drive units include:
- Performance Line CX (BDU3741)
- Performance Line CX Race (BDU3751)
- Performance Line SX
- Active Line Plus
- Cargo Line
- And other Gen 4+ systems

### What You Need
- **Bosch eBike Flow app** installed with a registered account
- A Generation 4+ Bosch eBike registered in the Flow app
- **Home Assistant** 2024.1.0 or newer
- Internet connection for cloud API access

### Optional (for extended features)
- **ConnectModule** — for live battery updates, charging status, and location tracking
- **Flow+ subscription** (~€30–50/year) — for real-time data via ConnectModule

## Installation

### Via HACS (Recommended)

1. Open HACS in Home Assistant
2. Click the three dots in the top right corner
3. Select **Custom repositories**
4. Add the repository URL and select **Integration** as the category
5. Click **Add**
6. Search for "Bosch eBike Flow" in HACS
7. Click **Download**
8. Restart Home Assistant

### Manual Installation

1. Copy the `custom_components/bosch_ebike` folder to your Home Assistant `config/custom_components/` directory
2. Restart Home Assistant

## Configuration

### Adding the Integration

1. Go to **Settings → Devices & Services**
2. Click **+ ADD INTEGRATION**
3. Search for **Bosch eBike Flow**
4. Follow the OAuth setup flow below

### OAuth Setup

> **Important:** You **must** use a **desktop/laptop browser** (not mobile) for initial setup.

1. Click "Add Integration" and select "Bosch eBike Flow"
2. An authorization URL will be displayed — **open it in a new browser tab**
3. **Before logging in**, open **Developer Tools** (press F12)
4. Switch to the **Network** tab in Developer Tools
5. Log in with your **Bosch eBike Flow app** credentials
6. After login, the page will show an error — **this is expected**
7. In the Network tab, find the failed redirect request (shown in red). It will look like:
   ```
   oauth2redirect?state=akY...&code=dd6...5f8
   ```
8. Right-click that entry and select **Copy → Copy URL**
9. The URL should look like:
   ```
   onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect?state=akY...&code=dd6...5f8
   ```
10. Paste the **complete URL** (or just the code value) back into Home Assistant
11. If you have multiple bikes, select which one to monitor

### Options

After setup, you can configure:
- **Update interval** — How often to poll the Bosch API (default: 5 minutes, minimum: 1 minute)

## Troubleshooting

### Integration won't load
- Check Home Assistant logs for errors
- Ensure you're running Home Assistant 2024.1.0 or newer
- Verify the `custom_components/bosch_ebike` folder is correctly placed

### OAuth login fails
- Make sure you're using your **Bosch eBike Flow** app credentials (not eBike Connect)
- Use a **desktop browser** — mobile browsers may not work
- Enable Developer Tools **before** logging in
- Look for the redirect URL in the **Network** tab, not the address bar

### No data showing
- The bike must be synced with the Flow app at least once
- Battery data updates when the bike is powered on or charging
- Some sensors require a **ConnectModule** and **Flow+ subscription**

### Sensors show "Unknown"
- This is normal for sensors that require a ConnectModule when one isn't installed
- The bike must have been recently synced via the Flow app

## Debug Logging

Enable debug logging in `configuration.yaml`:

```yaml
logger:
  default: warning
  logs:
    custom_components.bosch_ebike: debug
```

## Disclaimer

This is an **unofficial** integration and is not affiliated with, endorsed by, or supported by Bosch eBike Systems. It uses a reverse-engineered API that may change at any time.

## License

MIT License
