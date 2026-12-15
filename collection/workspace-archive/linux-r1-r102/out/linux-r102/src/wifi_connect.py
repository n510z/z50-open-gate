"""Connect a Z50 running R88 to a WPA2-Personal network over its USB console."""
import base64
from getpass import getpass
import hashlib
import re

from bt_console import Console


def profile(ssid, password):
    name = ssid.encode("utf-8")
    secret = password.encode("utf-8")
    if not 1 <= len(name) <= 32:
        raise ValueError("SSID must be 1 to 32 bytes")
    if re.fullmatch(rb"[0-9a-fA-F]{64}", secret):
        key = secret.decode("ascii")
    elif 8 <= len(secret) <= 63:
        key = hashlib.pbkdf2_hmac("sha1", secret, name, 4096, 32).hex()
    else:
        raise ValueError("WPA2 key must be 8 to 63 bytes or 64 hexadecimal digits")
    return (f"ctrl_interface=/run/z50-wifi\nnetwork={{\n ssid={name.hex()}\n"
            f" scan_ssid=1\n key_mgmt=WPA-PSK\n proto=RSN\n psk={key}\n}}\n").encode()


def main():
    console = Console()
    try:
        scan = console.run("wifi scan", 45)
        print(scan)
        if "Scan complete:" not in scan:
            raise SystemExit("Camera scan did not complete")
        data = profile(input("SSID: "), getpass("WPA2 password: "))
        checksum = hashlib.sha256(data).hexdigest()
        target = "/run/z50-wifi/network.conf"
        if console.run(f"upload begin {target} {len(data)}").strip() != f"ready {len(data)}":
            raise SystemExit("Camera could not start profile upload")
        if console.run("upload data 0 " + base64.b64encode(data).decode()).strip() != "ok 1":
            raise SystemExit("Camera could not receive profile")
        if not console.run("upload end " + checksum).startswith(f"saved {target} "):
            raise SystemExit("Camera could not save profile in RAM")
        result = console.run("wifi join", 90)
        print(result)
        if "Wi-Fi connected, IPv4 " not in result:
            raise SystemExit(1)
    finally:
        console.port.close()


if __name__ == "__main__":
    main()
