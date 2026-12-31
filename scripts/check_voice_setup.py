"""Test only an ephemeral Android emulator, with fabricated input."""

import os
import subprocess
import time
import xml.etree.ElementTree as ET

APP = "io.github.glasgowm148.kodivoice"


def adb(*args):
    return subprocess.check_output(
        ["adb", "-s", "emulator-5554", *args], timeout=25
    ).decode()


def controls():
    for _ in range(3):
        adb("shell", "uiautomator", "dump", "/data/local/tmp/voice-test.xml")
        data = adb("exec-out", "cat", "/data/local/tmp/voice-test.xml")
        nodes = [
            n.attrib
            for n in ET.fromstring(data).iter("node")
            if n.get("package") == APP
        ]
        if nodes:
            return nodes
        time.sleep(0.5)
    raise RuntimeError("No setup activity")


def key(name):
    adb("shell", "input", "keyevent", "KEYCODE_" + name)
    time.sleep(0.4)


def launch():
    adb("shell", "am", "start", "-W", "-a", APP + ".LISTEN", "-p", APP)
    time.sleep(1)


def move_to(predicate):
    for _ in range(5):
        if any(predicate(n) and n["focused"] == "true" for n in controls()):
            return
        key("DPAD_DOWN")
    raise RuntimeError("Could not move to next setup field with D-pad")


def save_check():
    nodes = controls()
    assert any(n["text"] == "8765" for n in nodes)
    assert any(n["password"] == "true" for n in nodes), (
        "The token field must remain masked"
    )
    move_to(lambda n: n["password"] == "true")
    adb("shell", "input", "text", "SyntheticVoiceTest")
    move_to(
        lambda n: (
            n["class"].endswith("Button") and n["text"].lower() == "save on this tv"
        )
    )
    key("DPAD_CENTER")
    assert any("Saved privately" in n["text"] for n in controls()), (
        "Missing save confirmation"
    )
    print("Setup, masked field, remote focus and save confirmed")


def main():
    if (
        os.getenv("GITHUB_ACTIONS") != "true"
        or os.getenv("ANDROID_SERIAL") != "emulator-5554"
    ):
        raise SystemExit("Requires a fresh GitHub Actions emulator")
    if adb("shell", "getprop", "ro.kernel.qemu").strip() != "1":
        raise SystemExit("Refusing to change settings on a physical device")
    launch()
    save_check()
    adb("shell", "am", "force-stop", APP)
    launch()
    response = adb("shell", "dumpsys", "window")
    focus = next(
        (line for line in response.splitlines() if "mCurrentFocus" in line), ""
    )
    assert "permissioncontroller" in focus

    adb("shell", "am", "force-stop", APP)
    adb("shell", "pm", "clear", APP)
    adb("shell", "settings", "put", "system", "font_scale", "1.55")
    time.sleep(1)
    print("Testing large type")
    launch()
    save_check()


if __name__ == "__main__":
    main()
