"""Use the disposable CI emulator only. Do not connect to a Bluetooth peer."""
import re
import subprocess
import time
import xml.etree.ElementTree as ET


def adb(*args):
    return subprocess.check_output(["adb",*args],timeout=35).decode("utf-8","replace")


def screen():
    adb("shell","uiautomator","dump","/sdcard/probe-test.xml")
    return list(ET.fromstring(adb("exec-out","cat","/sdcard/probe-test.xml")).iter("node"))


def find(nodes,label):
    for node in nodes:
        if label in (node.get("text"),node.get("content-desc")):
            return node
    raise AssertionError("Missing "+label+" in "+str([node.get("text") for node in nodes]))


def tap(nodes,label):
    x1,y1,x2,y2=map(int,re.findall(r"\d+",find(nodes,label).get("bounds")))
    adb("shell","input","tap",str((x1+x2)//2),str((y1+y2)//2))
    time.sleep(.6)
    return screen()


def main():
    result=adb("install","-g","synthetic.apk")
    assert "Success" in result, result
    adb("logcat","-c")
    adb("shell","am","start","-W","-n","org.flowprobe.authprobe/org.flowprobe.MainActivity")
    time.sleep(2)
    home=screen()
    # A cold image can show an onboarding tip above the app's first frame.
    if any(v.get("text")=="Got it" for v in home):
        home=tap(home,"Got it")
    assert find(home,"Arm switching").get("enabled")=="false"
    assert find(home,"Auto switch").get("enabled")=="false"
    adb("shell","input","keyevent","KEYCODE_HOME")
    adb("shell","am","start","-W","-n","org.flowprobe.authprobe/org.flowprobe.MainActivity")
    home=screen()
    assert find(home,"Connect Flow").get("enabled")=="false"
    find(home,"MX Master 4")
    find(home,"MX Keys B")
    journal=tap(home,"Logs")
    find(journal,"Copy summary")
    journal=tap(journal,"Copy all")
    find(journal,"Save .txt")
    settings=tap(journal,"Settings")
    find(settings,"Flow profile")
    flow=tap(settings,"Flow")
    find(flow,"Arm switching")
    print("PASS: installed and launched on Android, all four pages, clipboard action and disabled Arm.")
    result=adb("install","-g","session-test.apk")
    assert "Success" in result,result
    report=adb("shell","am","instrument","-w","org.flowprobe.smoketest/.SessionSmoke")
    assert "SERVICE_CHECK_PASSED" in report,report
    print("PASS: foreground service survived Activity destruction and Disconnect stopped the simulated run.")


if __name__=="__main__":
    try:
        main()
    except Exception:
        print(adb("logcat","-d","-s","AndroidRuntime:E","art:E")[-4800:])
        raise
