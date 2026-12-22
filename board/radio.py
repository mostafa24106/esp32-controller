"""Start the offline network and read the native ESP32 station table."""
import network
import sys


def start(cfg):
    if sys.implementation.version[:3] < (1, 29, 0):
        raise ValueError("Install MicroPython 1.29.0 or newer")
    if len(cfg.TEAM_NUMBER) != 2 or not cfg.TEAM_NUMBER.isdigit():
        raise ValueError("Set the two-digit TEAM_NUMBER in config.py")
    if not 8 <= len(cfg.WIFI_PASSWORD) <= 63 or any(not 32 <= ord(c) <= 126 for c in cfg.WIFI_PASSWORD):
        raise ValueError("Set an 8-63 character ASCII Wi-Fi password")
    network.WLAN(network.WLAN.IF_STA).active(False)
    ap = network.WLAN(network.WLAN.IF_AP)
    ap.active(True)
    try:
        ap.config(ssid="CN-Team" + cfg.TEAM_NUMBER, security=network.WLAN.SEC_WPA2,
                  key=cfg.WIFI_PASSWORD, max_clients=6)
        if ap.ifconfig()[0] != "192.168.4.1":
            ap.ifconfig(("192.168.4.1", "255.255.255.0", "192.168.4.1", "192.168.4.1"))
    except Exception:
        ap.active(False)
        raise
    return ap


def stations(ap, allowed):
    # v1.29 native port: (six MAC bytes, IPv4 string or None).
    # Hosted or unknown layouts cannot establish an IP/MAC association.
    result = []
    for row in ap.status("stations"):
        if not isinstance(row, tuple) or not row:
            continue
        raw = row[0]
        if not isinstance(raw, bytes) or len(raw) != 6:
            continue
        mac = ":".join("%02X" % b for b in raw)
        ip = row[1] if len(row) == 2 and isinstance(row[1], str) else None
        result.append(dict(mac=mac, ip=ip, allowed=mac in allowed))
    return result
