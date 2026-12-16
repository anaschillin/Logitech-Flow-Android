# Logitech-Flow-Android

Flow Probe is an experimental Android client for Logitech Flow on Windows. It lets a tablet respond to a Windows PC running Logi Options+ on the same local network.

**v0.15 tests host registration and screen layout.** Discovery and the initial encrypted connection worked on a Galaxy Tab S8 Ultra with an MX Master 4 and Options+ 3.0.1033036. Registration, screen positioning and sustained connectivity still need confirmation on the physical devices.

| Feature | Status |
| --- | --- |
| Identify a paired MX Master 4 over Bluetooth | Tested on the tablet |
| Respond to discovery and appear in Options+ | Tested on the tablet with v0.14 |
| Register a device and follow the PC's layout | Implemented in v0.15 and tested with a simulated peer |
| Keepalive replies and connection recovery | Tested over local sockets and with a simulated clock |
| Screen-edge switching, keyboard control and clipboard sharing | Outside this build |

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

See [Testing Flow Probe with Windows](TESTING.md) for the layout check, 30-minute test, reconnection steps and diagnostic counters.

## Privacy

The app uses Bluetooth and local networking. Active mode is opt-in and restricted to one configured PC. Android stores the tablet name and a PC identity fingerprint. Each new run reads the paired mouse again. The APK contains device-specific encrypted samples and a selector digest. Keep APKs, captures, diagnostic logs, Windows settings and signing files private.

## Source map

| File | Role |
| --- | --- |
| `java/Host.java` | Discovery, registration, screen layout and session management |
| `screen.py`, `bluetooth.py`, `auth_probe.py`, `discovery.py` | Android interface, Bluetooth and worker code |
| `build.py`, `jvm.py`, `java/ReadClass.java` | Offline APK builder and Java-to-DEX translation for the subset used here |
| `verify_apk.py`, `verify_dex.py` | Package, signing and bytecode structure checks |
| `test_*.py`, `java/HostTest.java` | Python tests and simulated PC |
| `java/AuthWorker.java` | Desktop test double, excluded from the APK |

## References

Reference material includes Options+ 3.0.1033036, [community packet notes](https://github.com/freakstatic/logi-flow-protocol-re/blob/main/docs/packet-reference.md), [thekogans serialization](https://github.com/thekogans/util/blob/master/src/SizeT.cpp) and [thekogans key exchange](https://github.com/thekogans/crypto/blob/master/src/DHEKeyExchange.cpp). This project is unaffiliated with Logitech.
