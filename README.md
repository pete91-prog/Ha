# Home Assistant: Bosch eBike Flow

This repository contains a **custom integration** for [Home Assistant](https://www.home-assistant.io/) that reads bike data from the same Bosch **Connected Biking** cloud used by the **Bosch eBike Flow** mobile app (Gen 4 smart system).

## Requirements

- Home Assistant **2024.1** or newer (tested patterns use modern `ConfigEntry` APIs).
- A Bosch account that works in the **eBike Flow** app.
- Internet access (cloud polling).

**Note:** Live state-of-charge updates from the ConnectModule typically require an active **eBike Flow** subscription where Bosch exposes the live SoC API. Without it, battery values fall back to the last values stored in the bike profile.

## Install

1. Copy the folder `custom_components/bosch_flow` into your Home Assistant configuration directory (next to your `configuration.yaml`).
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and choose **Bosch eBike Flow**.

## First-time login (OAuth code)

The Flow app uses OAuth2 with PKCE and a custom redirect URI (like the official mobile app). Home Assistant cannot complete that redirect automatically, so the setup flow asks you to paste an authorization **code** manually:

1. Start adding the integration; copy the **authorization URL** shown in the form.
2. Open that URL in a **desktop browser**, sign in with your Bosch Flow credentials, and complete login until the browser tries to open `onebikeapp-ios://…` (it may show an error; that is expected).
3. Copy the full redirect URL from the address bar (or from browser dev tools). It contains `code=…` (and often `session_state=…`).
4. Paste either the **full URL** or just the **`code` value** into Home Assistant and submit.
5. If you have more than one bike, pick the one to expose in this config entry. Add the integration again for additional bikes.

## Entities

Sensors include battery level, remaining energy, capacity, estimated range (min/max), odometer, charge cycles, lifetime energy, and software versions where the API provides them. A **Charging** binary sensor reflects charging state when available.

## Options

After setup, open the integration’s **Configure** to change the polling interval (minutes).

## Disclaimer

This integration talks to Bosch’s public identity and rider-profile endpoints using the same OAuth client id as the official Flow app ecosystem. It is not affiliated with or endorsed by Bosch. Bosch may change their APIs at any time.

## License

MIT (see repository root if a `LICENSE` file is present).
