# Flow Probe for Android

Flow Probe is an experimental Android client for an MX Master 4 and MX Keys B. It combines manual Easy-Switch over Bluetooth with a one-PC Logitech Flow experiment. This independent project is unaffiliated with Logitech.

## Using v0.17

**Home** has a card for each peripheral, a **Switch both** toggle and a persistent **Arm switching** button. An update signed with the same certificate keeps the existing tablet name and remembered PC. Use the tablet touchscreen when testing a switch.

| Channel | Default label | Role |
| --- | --- | --- |
| 1 | Personal PC | Windows computer running Options+ |
| 2 | Work PC | Manual Bluetooth switch destination |
| 3 | Tablet | Android destination for an incoming Flow request |

- **Manual switching** works without a Flow session. Pair in Android first. Connect each device on its card and tap a channel that is already paired. The current channel is highlighted only when the device reports it. A request can temporarily disconnect the Bluetooth handle while the device is on another channel; returning to the app automatically retries the remembered pairing when it comes back to channel 3. Android cannot command an absent Bluetooth device.
- **Switch both** checks both devices before sending separate requests. A partial switch is possible. Confirm the result on the device LEDs.
- **Flow** shows the PC layout and session counters. With the mouse on channel 3, connect to Flow and wait for the listening status. Switch the mouse to channel 1 and open Flow on the PC. Once the layout is confirmed and compatible, tap **Arm switching**. Cross the shared edge within 60 seconds. Tap **Disarm** to cancel. Registration and heartbeat replies have been observed on hardware. A physical PC-to-tablet edge handoff remains experimental.
- **Logs** keeps a bounded, timestamped event history and one current snapshot. Use **Copy logs** on Home or **Copy all** on Logs for a full report. **Copy summary** includes session and crossing counts. Share or save a UTF-8 text file using the Android picker. The Flow worker remains alive when the Activity loses focus; use the explicit stop control to end it. Copying works without leaving the app.
- **Settings** saves the private PC address, tablet name, channel labels, exact Android paired names and appearance. Disconnect before saving changes. Forget the local PC fingerprint before changing an established PC address or tablet name.

See [Testing with Windows](TESTING.md) for steps and the diagnostic counter guide.

## Building and testing

The app uses the [Material Components for Android](https://github.com/material-components/material-components-android) library with a Material 3 DayNight theme. Gradle compiles the UI and Android resources. The local Python builder appends the protocol and device-specific bytecode and signs the complete package. **The unsigned Gradle output is an intermediate build.** It lacks the application and activity until the Python step.

Use Python 3.10+, a JDK 21 installation, Gradle 8.9, Android SDK 35 and Android build tools 35.0.0. Set ANDROID_HOME to the SDK directory. The target device needs Android 12 or newer.

~~~shell
python -m pip install -r requirements.txt
python -m unittest -v
gradle -p android :app:assembleRelease :app:testReleaseUnitTest
~~~

The tests use synthetic credentials, simulated timing and loopback sockets. The UI tests exercise the real Android views with synthetic display state. Run the following on a development machine to verify the full packaging pipeline with disposable test data.

~~~shell
python ci/synthetic_build.py
~~~

Do not install a synthetic build over a personal installation. It has a temporary certificate and cannot identify your mouse.

### Personal build

Use your existing local sample file from the v0.12 personal-PC check. Sample collection and real captures are excluded from the repository. The file contains 18 encrypted discovery frames for the paired mouse and PC. Set the following values in the same terminal. The address is an example. Keep the signing key and matching certificate together outside the repository.

~~~powershell
$env:FLOW_PC_IP = "192.168.42.23"
$env:FLOW_SAMPLES = "$HOME\FlowPrivate\discovery_frames.json"
$env:FLOW_SIGNING_KEY = "$HOME\FlowPrivate\debug-key.pem"
python build.py Flow-Probe-v0.17.apk
python verify_apk.py Flow-Probe-v0.17.apk $env:FLOW_SAMPLES
~~~

By default the builder uses the release output under the local Android module. Set FLOW_UI_APK to the path to an unsigned UI package built from this revision if Gradle ran on a different machine. Build only from trusted source. The builder can create a development key for first installation. Reuse the original key and certificate to update an installation.

## Data handling

Keep personalised APKs private. They include the configured PC address, encrypted sample envelopes and a digest of the device selector. The key used to sign the app stays outside the package. The app uses Bluetooth and local networking. The network worker accepts a single configured PC. It never initiates outbound TCP, scans a subnet, handles clipboard transfers or injects input. Android clipboard access is write-only for user-selected diagnostic copying.

The app retains settings and the remembered peer fingerprint in private preferences. It does not save the hardware authentication secret or packet payloads in diagnostics. A scroll filter affects the visible list only. Clearing the event history preserves live session counters. Sharing and saving are explicit user actions.

## Source guide

| Path | Purpose |
| --- | --- |
| android/app | Native Material 3 UI, icons and Android view tests |
| java/Host.java | Discovery, layout, heartbeat and one-shot reply |
| java/Dashboard.java | Profile validation, redaction and compact event journal |
| screen.py, exports.py | Android lifecycle, UI state, command routing and local export |
| bluetooth.py, manual.py | Independent Bluetooth connections and manual controls |
| auth_probe.py, discovery.py | Paired-mouse verification and worker |
| build.py, jvm.py, java/ReadClass.java | Local compiler, DEX assembly and APK packaging |
| ci | Synthetic package and disposable emulator tests |

## References

The protocol experiment used Options+ 3.0.1033036, [community packet notes](https://github.com/freakstatic/logi-flow-protocol-re/blob/main/docs/packet-reference.md), [thekogans serialization](https://github.com/thekogans/util/blob/master/src/SizeT.cpp) and [thekogans key exchange](https://github.com/thekogans/crypto/blob/master/src/DHEKeyExchange.cpp).
