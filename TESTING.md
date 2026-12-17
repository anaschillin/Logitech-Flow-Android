# Testing Flow Probe v0.17

## Manual switching

1. Start with Flow disconnected. Put the mouse and keyboard on the tablet channel and open **Home**. Connect each device separately. If a name does not match, enter its exact Bluetooth name in **Settings**.
2. With **Switch both** off, tap channel 1 on the mouse card. Check the LED and verify that the keyboard stays on the tablet. Use the mouse’s physical channel button to return. Reconnect.
3. Repeat with channel 2 on the keyboard. Confirm that the mouse stays on the tablet. The tablet cannot switch back a device that is away on Bluetooth.
4. With both cards connected, enable **Switch both** and tap an available channel. Check both LEDs. Two independent Bluetooth requests may complete differently. Disable **Switch both** again for the edge test.

## Test the incoming edge

1. Confirm that the Windows PC on channel 1 still uses the address shown in Settings. Use a trusted home network. Close any other Flow Probe listener on the tablet. Keep other computers out of this test.
2. Install your signed APK. An in-place update requires the same signing certificate as the installed version. Keep the existing tablet name so Options+ can recognise the same entry.
3. With the mouse awake on tablet channel **3**, allow Nearby devices if asked. Use the mouse card to connect or reconnect. Wait for **Connected · Channel 3**. You can leave the keyboard where it is.
4. Tap **Connect Flow** or **Reconnect Flow**. Wait for **Listening for PC**. Switch the mouse to channel **1**, then open the mouse's Flow page on your personal PC. If necessary, use its usual search for another computer. A Bluetooth disconnect at this point is expected.
5. Wait for **Ready to arm**. In Windows Options+, place the tablet tile directly next to the PC 1 tile. Make sure they share an edge, with no third screen between them. For an isolated mouse test, turn off **Link Keyboard** in Options+ if it is enabled. The PC determines whether a linked keyboard follows the mouse.
6. On the tablet, tap **Arm switching** with your finger. Keep Flow Probe visible and focused. You can cancel by tapping the button again. If the button is unavailable, read the first status lines for a disabled screen, a channel conflict or an unconfirmed layout.
7. Within 60 seconds, move the pointer on PC 1 through the middle of the edge facing the tablet. Hold Ctrl while crossing if Options+ uses that mode. Avoid the corners for this test. Keep moving the mouse over the open Flow Probe app on the tablet for a few seconds.
8. Check that the pointer now moves on the tablet and note the physical mouse channel. The app does not reposition the Android pointer. Return to the PC with the mouse's Easy-Switch button 1. Tap Arm again before another test. Wait at least 10 seconds between accepted crossings.

## Capture a diagnostic report

After one attempted crossing, tap **Copy logs** on Home. Paste the report and include the physical channel shown on the mouse. The **Logs** screen has **Copy summary**, a text export, the Android share sheet and filters for Flow, Bluetooth, switching and errors. Swipe the filters sideways on a narrow screen. Tap **Pause scroll** before reading earlier entries. **Clear** removes event history while keeping the current session status.

Use **Latest status** to see one complete counter block. Scheduled screen updates with unchanged counters do not create a new copy of the block.

## Read the edge counters

Compare the counts before and after a single crossing. They accumulate until the run ends.

| Change | Interpretation |
| --- | --- |
| Edge stays at zero | No matching crossing request reached this session. Check the tile arrangement, Ctrl option and the direction of travel |
| Edge increases but Reply does not | Check Blocked and Invalid, confirm the layout is active, then tap Arm again and try the middle of the edge |
| Reply increases | Android sent the channel 3 response to Windows. This alone does not prove the physical switch |
| Motion increases | While a reply was pending, this activity saw a mouse move or hover from an input device named MX Master 4 or MX Master 4 Mouse |
| No motion increases | No matching in-app motion was detected within 20 seconds. Note whether the pointer actually moved and which channel the mouse shows. Android may expose a different device name |
| Enabled | These three flags indicate Flow, PC 1 and tablet status in that order. All three must be enabled |
| Global ignored / Other device | Unhandled message counts. No payloads or screen coordinates are printed |

The gate closes after an accepted request, timeout, cancellation or disconnect. An unlisted tablet, a disabled screen, an incompatible linked-keyboard channel, an unexpected direction or a zero/control value cannot trigger a reply. Android does not initiate a reverse handoff, take global ownership, inspect clipboard contents or inject input.

## Optional stability check

Leave the two devices awake and connected until Flow Probe displays **30 min confirmed on one connection**. The timer advances with authenticated PC traffic and never adds separate connections together. Use **Copy summary** to include counters and the last issue. Report what happened to the pointer. No captures, keys or Windows settings files are needed.

Do not reset Windows Flow, remove a receiver, change pairings or install anything on the other computer. If Options+ offers only a reset or an existing host would have to be removed, stop the test.

## Disconnect and resume

- **Disconnect** ends this run. Putting the app in the background does not stop active mode; the application-owned worker keeps the verified session alive. Returning to the app retries remembered Bluetooth handles. Switching between in-app pages keeps it running. Android configuration changes such as a hardware keyboard change keep the worker alive.
- A dropped session returns to listening for up to three minutes and uses a new handshake. Reopen Flow search on PC 1 if needed. The app pauses after five unsuccessful connections. For a remembered PC it can reopen the ports after a temporary socket failure, up to three times.
- After restarting the app, put the mouse back on **3**, wait for the ready message and tap **Reconnect Flow**. Switch the mouse to **1** when listening. The name and a PC identity fingerprint persist. The app reads the mouse again for each new run. There is no unattended login, background service or on-boot listener.
- **Forget saved PC** requires a second tap while disconnected. It clears the saved fingerprint and unlocks the name. It leaves Windows settings and Bluetooth pairings intact. The tablet name remains until edited.

## Reading the results

| Indicator | What it measures |
| --- | --- |
| ClientHello, ServerHello, Promote, Session | Progress through the encrypted connection, including verification of the first session packet |
| ClientDevice / ServerDevice | Accepted device registration requests and tablet replies written to TCP |
| Settings in / out | Valid settings received and replies sent. The app skips repeated or conflicting changes |
| Listed | Number of PC layouts that named this tablet on channel 3. A proposal alone does not increase it |
| Confirmed | Longest uninterrupted interval after the PC listed the tablet, through the last authenticated session message |
| Current / Longest | Connection time after compatible settings arrived. These can include time waiting for confirmation |
| Heartbeat in / out | Keepalive packets received and replies sent. The app does not initiate heartbeats |
| Conflicts | Occupied slot, removal marker, mismatched PC row or unusable revision. The client withholds its reply |
| Drops / Recovered / Rebinds | Interrupted sessions, resumed settings exchanges and attempts to reopen local sockets |
| Last issue, Frame, flags, part, bytes, kind | Stage and numeric format information for diagnosis. Kind 1 means connect, 2 means settings, 3 means an ignored device message and 4 means an edge request |

If the PC shows the tablet but **Listed** stays at zero, try moving its tile once. Report whether the new position stays in place. The tablet appearing in discovery alone does not prove stable registration.

## Scope and privacy

Registration is opt-in and limited to the configured personal PC and the verified mouse. Windows controls its saved Flow layout. The tablet proposes its own name only for an empty channel 3 row. It preserves existing PC rows, the keyboard map, ordering and PC preferences. A conflicting name or removal marker prevents an update. Only the one-shot PC-to-tablet reply is implemented. The manual controls are independent Bluetooth requests. The Flow session never transfers the clipboard or files and never injects input. It cannot enforce settings or behaviour on Windows.

The app requests BLUETOOTH_CONNECT and INTERNET. AndroidX also declares a package-private receiver permission. The passive listener and offline packet test remain available. Active discovery uses directed replies on UDP 59870 and 59871. The TCP listener on 59869 checks the source before reading application data. Connections from other addresses are closed. No outbound TCP connection or LAN-wide discovery broadcast is initiated. The IP filter and stored fingerprint help restrict matching. The fingerprint is derived from a host name, mouse selector and IP and is not an independent proof of PC identity.

The event journal stays in process memory until you copy, share or export it. It stores local profile settings and a peer fingerprint after receiving compatible PC settings. It clears the main session and key buffers on exit. Crypto providers and the Android runtime can retain internal copies. Keep the APK private because it includes 18 encrypted sample envelopes from the personal PC and a digest of the mouse selector.
