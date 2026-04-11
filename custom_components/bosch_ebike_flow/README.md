# Bosch eBike Flow (Home Assistant Custom Integration)

This custom integration connects Home Assistant to the Bosch eBike Flow cloud API.

It supports:
- OAuth2 login using your Bosch Flow account (SingleKey ID)
- Selecting one bike from your account
- Periodic cloud polling for:
  - Battery level
  - Charging state
  - Charger connected state
  - Remaining battery energy
  - Odometer
  - Reachable range (ECO/TOUR/SPORT/TURBO)
  - Last ride distance

## Installation

Copy this folder to your Home Assistant config:

```text
config/custom_components/bosch_ebike_flow
```

Then restart Home Assistant.

## Configuration

1. In Home Assistant, go to **Settings -> Devices & Services**.
2. Click **Add Integration** and search for **Bosch eBike Flow**.
3. The flow shows an authorization URL:
   - Open it in a desktop browser.
   - Log in to Bosch SingleKey ID.
   - Use browser developer tools to copy the redirect URL:
     `onebikeapp-ios://com.bosch.ebike.onebikeapp/oauth2redirect?...&code=...`
4. Paste the full redirect URL (or just the code value) into the setup form.
5. If multiple bikes are present, select the bike to add.

## Notes

- Bosch does not provide a public consumer Flow API reference. This integration is based on known endpoints used by the official app.
- Some live fields depend on ConnectModule availability and bike online status.
