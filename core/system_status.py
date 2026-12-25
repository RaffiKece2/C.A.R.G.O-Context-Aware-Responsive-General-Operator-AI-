
import subprocess
import asyncio
import re

import psutil


# ==========================================
# BATTERY MONITOR
# ==========================================

def get_battery_status():

    try:
        battery = psutil.sensors_battery()

        if battery is None:
            return {
                "available": False,
                "percent": None,
                "status": "Tidak tersedia"
            }

        if battery.power_plugged:
            status = "Charging"
        else:
            status = "Discharging"

        return {
            "available": True,
            "percent": battery.percent,
            "status": status
        }

    except Exception:
        return {
            "available": False,
            "percent": None,
            "status": "Unknown"
        }


# ==========================================
# WI-FI MONITOR
# ==========================================

def get_wifi_status():

    try:
        result = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=5
        )

        output = result.stdout

        ssid_match = re.search(
            r"^\s*SSID\s*:\s*(.+)$",
            output,
            re.MULTILINE
        )

        state_match = re.search(
            r"^\s*State\s*:\s*(.+)$",
            output,
            re.MULTILINE | re.IGNORECASE
        )

        ssid = (
            ssid_match.group(1).strip()
            if ssid_match else None
        )

        state = (
            state_match.group(1).strip()
            if state_match else ""
        )

        if ssid and state.lower() == "connected":
            return {
                "connected": True,
                "ssid": ssid,
                "status": "CONNECTED"
            }

        return {
            "connected": False,
            "ssid": None,
            "status": "DISCONNECTED"
        }

    except Exception:
        return {
            "connected": False,
            "ssid": None,
            "status": "UNKNOWN"
        }


# ==========================================
# BLUETOOTH MONITOR
# ==========================================

async def read_bluetooth_radio():

    from winsdk.windows.devices.radios import (
        Radio,
        RadioKind,
        RadioState
    )

    radios = await Radio.get_radios_async()

    for radio in radios:

        if radio.kind == RadioKind.BLUETOOTH:

            return {
                "available": True,
                "enabled": radio.state == RadioState.ON,
                "status": (
                    "ACTIVE"
                    if radio.state == RadioState.ON
                    else "OFF"
                )
            }

    return {
        "available": False,
        "enabled": False,
        "status": "NOT DETECTED"
    }


def get_bluetooth_status():

    try:
        return asyncio.run(read_bluetooth_radio())

    except Exception:
        return {
            "available": False,
            "enabled": False,
            "status": "UNKNOWN"
        }


# ==========================================
# COMPLETE SYSTEM STATUS
# ==========================================

def get_system_status():

    return {
        "battery": get_battery_status(),
        "wifi": get_wifi_status(),
        "bluetooth": get_bluetooth_status()
    }
