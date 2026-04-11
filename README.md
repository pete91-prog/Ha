# Bosch eBike Flow for Home Assistant

Unofficial Home Assistant custom integration for Bosch smart-system e-bikes
that are registered in the Bosch Flow app.

## What this repository contains

This repo is structured as a HACS-friendly custom integration. Copy the
`custom_components/bosch_ebike` folder into your Home Assistant configuration
directory or install it as a custom repository with HACS.

## Current feature set

- Config flow for Bosch Flow OAuth login
- Manual desktop-browser authorization workflow for Bosch's mobile redirect URI
- Battery level, energy, range, distance, and charge-cycle sensors
- Charging and connectivity-oriented binary sensors
- Automatic access-token refresh
- Multi-bike account support

## Important limitations

This integration uses Bosch endpoints that are not publicly documented for Home
Assistant use. Because of that:

- Bosch may change the API without notice
- Initial setup requires a desktop browser and manual copy/paste of the
  redirect URL or authorization code
- Some live values are only available while the bike is online, charging, or
  otherwise syncing recent data to Bosch Cloud

## Installation

### HACS

1. Open HACS in Home Assistant
2. Add this repository as a custom integration repository
3. Install "Bosch eBike Flow"
4. Restart Home Assistant

### Manual

1. Copy `custom_components/bosch_ebike` into your Home Assistant
   `custom_components` directory
2. Restart Home Assistant
3. Add the integration from **Settings -> Devices & Services**

## Configuration notes

During setup the integration shows a Bosch authorization URL. Open that URL in
a desktop browser, sign in, then copy either:

- the full failing redirect URL that starts with
  `onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect`, or
- just the `code=...` value from that redirect URL

Paste that back into the Home Assistant config flow to finish setup.

## Files

- `custom_components/bosch_ebike/` - Home Assistant integration package
- `hacs.json` - HACS metadata

## Disclaimer

This is an unofficial project and is not affiliated with, endorsed by, or
supported by Bosch eBike Systems.

## License

MIT. This project adapts ideas from the community Bosch Flow integration work,
including Phil Barker's MIT-licensed `hass-bosch-ebike`.
