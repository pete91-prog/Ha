# Node-RED automations for Home Assistant Supervised

This folder contains an importable Node-RED flow for Bosch Flow eBike
automations running inside the Home Assistant Supervised Node-RED add-on.

## Included automations

The flow in `bosch-flow-supervised-flow.json` creates Home Assistant persistent
notifications for:

- Low battery while the bike is not charging.
- Charging target reached while charging.
- Charger connected/disconnected.
- Bike locked/unlocked.

The low-battery and charge-target automations suppress duplicate notifications
until the battery moves back outside the reset range.

## Prerequisites

1. Install and configure this Bosch Flow integration in Home Assistant.
2. Install the **Node-RED** add-on from **Settings > Add-ons > Add-on Store**.
3. Start the add-on with **Start on boot** and **Watchdog** enabled.
4. Confirm the Home Assistant websocket nodes are available in Node-RED.
   The Supervised add-on normally includes them. If they are missing, install
   `node-red-contrib-home-assistant-websocket` from **Manage palette**.

## Import the flow

1. Open Node-RED from the Home Assistant add-on.
2. Select **Menu > Import**.
3. Paste the contents of `bosch-flow-supervised-flow.json`.
4. Import the flow into a new tab.
5. Open the **Home Assistant Supervised** server config node and confirm it is
   set to use the Home Assistant add-on connection.

## Update entity IDs

Home Assistant creates entity IDs from your bike/device name, so the placeholders
in the flow must be replaced before deploying:

| Placeholder in flow | Replace with |
| --- | --- |
| `sensor.bosch_ebike_battery_level` | Your Bosch Flow battery level sensor |
| `binary_sensor.bosch_ebike_battery_charging` | Your Bosch Flow charging binary sensor |
| `binary_sensor.bosch_ebike_charger_connected` | Your Bosch Flow charger-connected binary sensor |
| `binary_sensor.bosch_ebike_bike_locked` | Your Bosch Flow lock binary sensor |

Find the real entity IDs in **Settings > Devices & services > Entities** by
filtering for your Bosch Flow device.

## Optional thresholds

The flow defaults to:

- Low battery: `25%`
- Charging target: `90%`

You can override those defaults with Node-RED environment variables:

```yaml
env_vars:
  - name: LOW_BATTERY_PERCENT
    value: "25"
  - name: CHARGE_TARGET_PERCENT
    value: "90"
```

If your Node-RED add-on version does not expose environment variables, edit the
`Low battery when not charging` and `Charging target reached` function nodes and
change the fallback values directly.

## Using mobile notifications instead

The provided flow uses `persistent_notification.create` so it works without any
phone-specific setup. To send notifications to the Home Assistant mobile app,
replace each `Notify ...` call-service node action with your mobile notify
service, for example:

```text
notify.mobile_app_your_phone
```

Keep the `title` and `message` fields from the existing node data.
