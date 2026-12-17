# Logitech-Flow-Android

Flow Probe is an experimental Android client for Logitech Flow on Windows. It lets a tablet respond to a Windows PC running Logi Options+ on the same local network.

**v0.16 tests one mouse handoff from the Windows PC to Android.** The PC must have listed the tablet in its Flow layout. Tap **Arm PC 1 to tablet** on the touchscreen to enable a single crossing for 60 seconds. The app starts each connection with handoff disabled.

| Feature | Evidence |
| --- | --- |
| MX Master 4 identification, discovery and encrypted connection | Tested with a Galaxy Tab S8 Ultra and Windows Options+ 3.0.1033036 |
| Registration and keepalive | The v0.15 device log shows the PC listed the tablet and 67 heartbeat replies were sent |
| Connection recovery | Four drops and four recoveries in the same run. The supplied excerpt shows 452 seconds confirmed |
| Windows-to-Android handoff | v0.16 passed synthetic and loopback tests. The physical move still needs verification |
| Android-to-Windows edge trigger, direct keyboard control and clipboard sharing | Outside this build |

The Android client can reply only to a verified request from the one configured PC for this paired mouse. It always identifies its own channel, button 3. Options+ on the source PC handles the physical switch. An existing Windows keyboard link can move the keyboard too. Disable Link Keyboard in Options+ for an isolated mouse test. Use Easy-Switch button 1 to return to the PC.

## Run the tests

Use Python 3.10 or newer and JDK 21 with `java` on the path. Run these commands from the repository root. The examples use the Windows `python` command. On systems where it is named `python3`, use that command instead.

```shell
python -m pip install -r requirements.txt
python -m unittest -v
```

The tests use synthetic device data and local loopback sockets. They require no mouse, Android device, Windows settings or private packet samples.

## Build a personal APK

This is a development snapshot of the single-PC build. It still requires a private sample set from the v0.12 personal-PC check. That check and its captured data are excluded from this repository. Without an existing sample set you can run the tests above, but you cannot build a personalised APK from this checkout alone.

| Local setting | Purpose |
| --- | --- |
| `FLOW_PC_IP` | Required private IPv4 address of your own Windows PC on Easy-Switch channel 1 |
| `FLOW_SAMPLES` | Path to a JSON array of 18 base64-encoded encrypted discovery frames from that PC and mouse. Defaults to `discovery_frames.json` beside the builder |
| `FLOW_SIGNING_KEY` | Path to your private development signing key. The builder generates a key and matching certificate if needed |

In PowerShell, replace the sample address and paths with your own values. Use an existing private directory outside the checkout.

```powershell
$env:FLOW_PC_IP = "192.168.42.23"
$env:FLOW_SAMPLES = "$HOME\FlowPrivate\discovery_frames.json"
$env:FLOW_SIGNING_KEY = "$HOME\FlowPrivate\debug-key.pem"
python build.py local-registration.apk
python verify_apk.py local-registration.apk $env:FLOW_SAMPLES
```

The builder uses the same configured address in the Android interface, passive listener and active Java client. It substitutes the address in a temporary source copy, leaving the checkout unchanged. Keep the private key and its matching certificate together for updates. Android requires the same signing certificate to update an installed copy.

## Try the client

Use a mouse already paired to the Windows PC on channel 1 and the Android tablet on channel 3. Open Flow Probe on channel 3, tap **Connect to PC 1**, then wait for **Listening** before switching the mouse to channel 1. Open the Flow page in Options+ and keep Flow Probe visible.

See [Testing Flow Probe with Windows](TESTING.md) for the edge test, the 30-minute stability check and troubleshooting.

## Privacy

The app uses Bluetooth and local networking. Active mode is opt-in and restricted to one configured PC. Android stores the tablet name and a PC identity fingerprint. Each new run reads the paired mouse again. The APK contains device-specific encrypted samples and a selector digest. Keep APKs, captures, diagnostic logs, Windows settings and signing files private.

## Source map

| File | Role |
| --- | --- |
| `java/Host.java` | Discovery, registration, layout, one-shot handoff and session management |
| `screen.py`, `bluetooth.py`, `auth_probe.py`, `discovery.py` | Android interface, Bluetooth and worker code |
| `build.py`, `jvm.py`, `java/ReadClass.java` | Offline APK builder and Java-to-DEX translation for the subset used here |
| `verify_apk.py`, `verify_dex.py` | Package, signing and bytecode structure checks |
| `test_*.py`, `java/HostTest.java` | Python tests and simulated PC |
| `java/AuthWorker.java` | Desktop test double, excluded from the APK |

## References

Reference material includes Options+ 3.0.1033036, [community packet notes](https://github.com/freakstatic/logi-flow-protocol-re/blob/main/docs/packet-reference.md), [thekogans serialization](https://github.com/thekogans/util/blob/master/src/SizeT.cpp) and [thekogans key exchange](https://github.com/thekogans/crypto/blob/master/src/DHEKeyExchange.cpp). This project is unaffiliated with Logitech.
