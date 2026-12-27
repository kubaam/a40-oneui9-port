"""Patch files extracted from the A40 vendor image: USB modes, boot animation, touch boost.

Usage: python fix_vendor.py DIR   (DIR holds init.exynos7904.rc, init.exynos7904.usb.rc, powerhint.json)
"""
import json
import sys
from pathlib import Path

MARK = "# One UI 9 port"

# One UI asks for these modes; without a rule for them USB stays dead.
# mode: (kernel functions, needs adbd, product id, device class)
USB = {
    "sec_charging": ("mtp", False, "0x6860", "0"),
    "sec_charging,adb": ("adb", True, "0x685d", "0"),
    "mtp,conn_gadget": ("mtp,conn_gadget", False, "0x6860", "0"),
    "ncm": ("ncm", False, "0x685d", "2"),
}

# surfaceflinger starts bootanim before the tethering APEX is mounted, so it fails to link, and
# init keeps restarting that service in the early mount namespace. A second service gets the full one.
BOOTANIM = f"""
{MARK}: boot animation once all libraries are available
service a40_bootanim /system/bin/bootanimation
    user graphics
    group graphics system
    disabled
    oneshot

on zygote-start
    start a40_bootanim
"""

LITTLE = "/sys/devices/system/cpu/cpu0/cpufreq/scaling_min_freq"
BIG = "/sys/devices/system/cpu/cpu6/cpufreq/scaling_min_freq"
NODES = [
    {"Name": "CpuLittleMinFreq", "Path": LITTLE, "Values": ["1690000", "1248000", "449000"], "ResetOnInit": True},
    {"Name": "CpuBigMinFreq", "Path": BIG, "Values": ["2392000", "1768000", "936000"], "ResetOnInit": True},
]
ACTIONS = [
    {"PowerHint": "INTERACTION", "Node": "CpuLittleMinFreq", "Value": "1248000", "Duration": 0},
    {"PowerHint": "INTERACTION", "Node": "CpuBigMinFreq", "Value": "1768000", "Duration": 0},
    {"PowerHint": "LAUNCH", "Node": "CpuLittleMinFreq", "Value": "1690000", "Duration": 0},
    {"PowerHint": "LAUNCH", "Node": "CpuBigMinFreq", "Value": "2392000", "Duration": 0},
]


def usb_rules() -> str:
    out = [f"\n{MARK}: modes requested by One UI\n"]
    for mode, (functions, adb, product, device_class) in USB.items():
        trigger = f"property:sys.usb.config={mode}"
        if adb:
            out.append(f"on {trigger}\n    start adbd\n")
            trigger = f"property:sys.usb.ffs.ready=1 && {trigger}"
        out.append(
            f"on {trigger}\n"
            "    write /sys/class/android_usb/android0/enable 0\n"
            "    write /config/usb_gadget/g1/idVendor 0x04e8\n"
            f"    write /config/usb_gadget/g1/idProduct {product}\n"
            f"    write /sys/class/android_usb/android0/functions {functions}\n"
            f"    write /config/usb_gadget/g1/bDeviceClass {device_class}\n"
            "    write /config/usb_gadget/g1/UDC ${sys.usb.controller}\n"
            "    write /sys/class/android_usb/android0/enable 1\n"
            "    setprop sys.usb.state ${sys.usb.config}\n"
        )
    return "\n".join(out)


def append(path: Path, text: str) -> None:
    old = path.read_text(encoding="utf-8")
    if MARK in old:
        raise SystemExit(f"{path} is already patched")
    path.write_text(old.rstrip("\n") + "\n" + text, encoding="utf-8", newline="\n")


def main() -> None:
    root = Path(sys.argv[1])
    append(root / "init.exynos7904.usb.rc", usb_rules())
    append(root / "init.exynos7904.rc", BOOTANIM)
    hints = root / "powerhint.json"
    data = json.loads(hints.read_text(encoding="utf-8"))
    data["Nodes"] += NODES
    data["Actions"] += ACTIONS
    values = {n["Name"]: n["Values"] for n in data["Nodes"]}
    assert len(values) == len(data["Nodes"]), "duplicate node name"
    assert all(a["Value"] in values[a["Node"]] for a in data["Actions"]), "action uses an unknown value"
    hints.write_text(json.dumps(data, indent=4) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
