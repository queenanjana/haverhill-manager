"""Driving the Android app on an emulator or phone through adb (REQ-031 acceptance tests).

The device is the one in ANDROID_SERIAL, or else the first phone adb lists (televisions are skipped). It must have the ntfy app installed as the
UnifiedPush distributor, pointed at the staging ntfy server and trusting the staging CA
(`scripts/test/android-device.sh` prepares an emulator that way).
"""

import os
import re
import shlex
import subprocess
import time
import xml.etree.ElementTree as ET
from functools import cache
from pathlib import Path

PACKAGE = "local.haverhill.app"
DISTRIBUTOR = "io.heckel.ntfy"
ROOT = Path(__file__).resolve().parents[3]
SDK = Path(os.environ.get("ANDROID_HOME", Path.home() / "Library/Android/sdk"))


def _run(args: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(SDK / "platform-tools/adb"), *args], capture_output=True, text=True, timeout=timeout)


@cache
def serial() -> str:
    chosen = os.environ.get("ANDROID_SERIAL")
    if chosen:
        return chosen
    listed = [
        line.split()[0] for line in _run(["devices"], 30).stdout.splitlines()[1:] if line.strip().endswith("device")
    ]
    for candidate in listed:
        traits = _run(["-s", candidate, "shell", "getprop", "ro.build.characteristics"], 30).stdout
        if "tv" not in traits:
            return candidate
    raise AssertionError("no Android phone or emulator: start one (scripts/test/android-device.sh)")


def adb(*args: str, timeout: int = 60) -> str:
    result = _run(["-s", serial(), *args], timeout)
    assert result.returncode == 0, f"adb {' '.join(args)}: {result.stderr or result.stdout}"
    return result.stdout


def require_device(distributor: bool = True) -> None:
    assert adb("shell", "getprop", "sys.boot_completed").strip() == "1", "the Android device has not finished starting"
    if distributor:
        assert DISTRIBUTOR in adb("shell", "pm", "list", "packages", DISTRIBUTOR), (
            "the ntfy app (UnifiedPush distributor) is not installed: run scripts/test/android-device.sh"
        )


def build_and_install(server_url: str, extra_ca: str | None) -> None:
    env = os.environ | {"HAVERHILL_SERVER_URL": server_url}
    if extra_ca:
        env["HAVERHILL_EXTRA_CA"] = extra_ca
    built = subprocess.run(
        [str(ROOT / "scripts/android/build-apk.sh"), "debug"], capture_output=True, text=True, env=env, timeout=900
    )
    assert built.returncode == 0, built.stderr[-2000:]
    apk = ROOT / "android/app/build/outputs/apk/debug/app-debug.apk"
    if PACKAGE in adb("shell", "pm", "list", "packages", PACKAGE):
        adb("uninstall", PACKAGE, timeout=60)
    adb("install", "-r", "-g", str(apk), timeout=300)  # -g grants notification permission


def launch() -> None:
    adb("shell", "am", "force-stop", PACKAGE)
    adb("shell", "monkey", "-p", PACKAGE, "-c", "android.intent.category.LAUNCHER", "1")


def screen() -> ET.Element:
    adb("shell", "uiautomator", "dump", "/sdcard/haverhill-ui.xml")
    return ET.fromstring(adb("shell", "cat", "/sdcard/haverhill-ui.xml"))


def texts(root: ET.Element) -> list[str]:
    return [n.get("text") or n.get("content-desc") or "" for n in root.iter("node")]


def wait_for_text(pattern: str, timeout: float = 60.0) -> ET.Element:
    deadline = time.monotonic() + timeout
    while True:
        root = screen()
        if any(re.search(pattern, t) for t in texts(root)):
            return root
        assert time.monotonic() < deadline, f"no {pattern!r} on screen; saw {texts(root)[:40]}"
        time.sleep(2)


def tap(node: ET.Element) -> None:
    left, top, right, bottom = map(int, re.findall(r"\d+", node.get("bounds", "")))
    adb("shell", "input", "tap", str((left + right) // 2), str((top + bottom) // 2))


def fields(root: ET.Element) -> list[ET.Element]:
    return [n for n in root.iter("node") if n.get("class") == "android.widget.EditText"]


def type_text(text: str) -> None:
    adb("shell", "input", "text", shlex.quote(text.replace(" ", "%s")))


def key(code: int) -> None:
    adb("shell", "input", "keyevent", str(code))


TAB, ENTER = 61, 66


def notifications() -> str:
    return adb("shell", "dumpsys", "notification", "--noredact")
