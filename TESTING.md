# Testing Flow Probe v0.19

## Verify the keyboard round trip

1. Install over v0.18. Keep the existing tablet entry, receiver pairings and screen positions. On PC 1, check that Options+ has the matching keyboard selected under **Keyboard Link**.
2. Wake the mouse and keyboard on Easy-Switch **3**. Enable **Switch both** on Home. Wait for **Live · Channel 3** on both cards before starting or reconnecting Flow. If either card is missing, check its exact paired name in Settings and tap **Connect**.
3. When the listener starts, tap channel **1** on either card. Check both devices work on PC 1. On the tablet, a requested channel is unconfirmed. A Bluetooth disconnect clears the tick. Changing channels on a PC with a physical button cannot update the tablet while the device is away.
4. Enable **Auto switch** on the tablet. Look for **Keyboard 3 mapped** in the log. **Keyboard 3 requested** means Android has offered the missing slot and is still waiting for Windows to report it. If you enabled Switch both after connecting, reconnect once with both cards live on 3.
5. Move from PC 1 across the shared edge. Check for **Both on tablet** and type a few characters into a blank note on the tablet. If only the mouse arrives, save the logs before pressing the keyboard’s physical Easy-Switch **3** button. This separates the Windows handoff from the Android return.
6. With both on 3, hover over the return edge in Flow Probe or on the optional strip. Check the pointer and keyboard on PC 1. Repeat with **Both to PC 1**. The log should show the keyboard request before the mouse request. If the keyboard is asleep, linked return waits. Turn off **Switch both** to move just the mouse back.

## Manual switching

1. Start with Flow disconnected. Put the mouse and keyboard on the tablet channel and open **Home**. Wait for both cards to show a live channel. Tap Refresh on each to confirm an independent read. If a name does not match, enter its exact Bluetooth name in **Settings**.
2. With **Switch both** off, tap channel 1 on the mouse card. Check the LED and verify that the keyboard stays on the tablet. Use the mouse’s physical channel button to return. Reconnect.
3. Repeat with channel 2 on the keyboard. Confirm that the mouse stays on the tablet. The tablet cannot switch back a device that is away on Bluetooth.
4. With both cards connected, enable **Switch both** and tap an available channel. Check both LEDs. Two independent Bluetooth requests may complete differently. Disable **Switch both** again for the edge test.

## Test the incoming edge

1. Confirm that the Windows PC on channel 1 still uses the address shown in Settings. Use a trusted home network. Close any other Flow Probe listener on the tablet. Keep other computers out of this test.
2. Install your signed APK. An in-place update requires the same signing certificate as the installed version. Keep the existing tablet name so Options+ can recognise the same entry.
3. With the mouse awake on tablet channel **3**, allow Nearby devices if asked. Use the mouse card to connect or reconnect. Wait for **Live · Channel 3**. You can leave the keyboard where it is.
4. Tap **Connect Flow** or **Reconnect Flow**. Wait for **Listening for PC**. Switch the mouse to channel **1**, then open the mouse's Flow page on your personal PC. If necessary, use its usual search for another computer. A Bluetooth disconnect at this point is expected.
5. Wait for **Ready to arm**. In Windows Options+, place the tablet tile directly next to the PC 1 tile. Make sure they share an edge, with no third screen between them. For an isolated mouse test, turn off **Link Keyboard** in Options+ if it is enabled. The PC determines whether a linked keyboard follows the mouse.
6. On the tablet, tap **Arm switching** with your finger. Keep Flow Probe visible and focused. You can cancel by tapping the button again. If the button is unavailable, read the first status lines for a disabled screen, a channel conflict or an unconfirmed layout.
7. Within 60 seconds, move the pointer on PC 1 through the middle of the edge facing the tablet. Hold Ctrl while crossing if Options+ uses that mode. Avoid the corners for this test. Keep moving the mouse over the open Flow Probe app on the tablet for a few seconds.
8. Check that the pointer now moves on the tablet and note the physical mouse channel. The app does not reposition the Android pointer. Return to the PC with the mouse's Easy-Switch button 1. Tap Arm again before another test. Wait at least 10 seconds between accepted crossings.

## Test continuous switching

1. Turn off **Switch both** for this mouse-only test. Install over v0.18. Leave the existing tablet entry in Options+ and use **Reconnect Flow** with the mouse on channel 3. Allow notifications if you want a background Disconnect action.
2. After the layout is confirmed, turn on **Auto switch** instead of Arm. For the first test choose a horizontal layout with PC 1 directly left of the tablet. Disable **Link Keyboard** if you want the keyboard to stay on the PC. Leave the tablet unlocked.
3. Cross the PC's right edge. Wait for **Mouse on tablet**. Move in from the centre of the tablet and hover for half a second at the middle of its left edge in full-screen Flow Probe. Keep the mouse buttons up. Hold Ctrl if Options+ requires it. Check that the mouse LED changes to 1 and the PC pointer moves. Windows may leave the pointer at its old position.
4. Repeat without disarming, disconnecting or editing the Windows layout. Allow three seconds between incoming crossings. The return edge needs a verified Bluetooth connection on channel 3 and has a short arrival delay to prevent bouncing back.
5. For use outside the app, tap **Other apps**. If prompted, allow Flow Probe to display over other apps in Android Settings. Return, tap **Other apps** and confirm **Show strip**. Switch to another app and hover over the green strip when the mouse is on the tablet. Use **Hide strip** to turn this off. You can revoke the system permission in Android Settings. The strip may be hidden by the OS or by an app handling sensitive content.
6. Switch manually to channel 1, put Flow Probe in the background and leave the existing connection for at least five minutes. Confirm the session continues or recovers using the saved PC. Check the notification, then repeat a round trip. Confirm that **Disconnect** removes the notification and the strip and stops automatic switching.

Only adjacent horizontal and vertical layouts have an automatic return edge. For custom layouts or failed hover tests use **Mouse to PC 1** or the mouse's channel 1 button on Home. For a device that is already away use its physical Easy-Switch button. If Bluetooth is slow to return, wake the mouse and tap its Connect button on channel 3. These controls do not require editing the Options+ layout.

## Capture a diagnostic report

After one attempted crossing, tap **Copy logs** on Home. Paste the report and include the physical channel shown on the mouse. The **Logs** screen has **Copy summary**, a text export, the Android share sheet and filters for Flow, Bluetooth, switching and errors. Swipe the filters sideways on a narrow screen. Tap **Pause scroll** before reading earlier entries. **Clear** removes event history while keeping the current session status.

Use **Latest status** to see one complete counter block. Scheduled screen updates with unchanged counters do not create a new copy of the block.

## Read the edge counters

Compare the counts before and after a single crossing. They accumulate until the run ends.

| Change | Interpretation |
| --- | --- |
| Edge stays at zero | No matching crossing request reached this session. Check the tile arrangement, Ctrl option and the direction of travel |
| Edge increases but Reply does not | Check Blocked and Invalid. Confirm Auto switch or arm one crossing. Avoid corners and wait for the cooldown |
| Reply increases | Android sent the channel 3 response to Windows. This alone does not prove the physical switch |
| Motion increases | While a reply was pending, this activity saw a mouse move or hover from an input device named MX Master 4 or MX Master 4 Mouse |
| BLE arrival | The app verified the mouse on channel 3 while awaiting a crossing in Auto switch mode. Movement is counted separately |
| No motion | No in-app motion or automatic Bluetooth arrival was confirmed within 20 seconds |
| Return edge · Mouse switch requested to PC 1 | Android submitted the local Bluetooth request. Confirm the actual switch with the LED and PC pointer |
| Enabled | These three flags indicate Flow, PC 1 and tablet status in that order. All three must be enabled |
| Global ignored / Other device | Unhandled message counts. No payloads or screen coordinates are printed |

One-shot mode disarms after a reply, timeout, cancellation or disconnect. Auto switch can resume only after a compatible PC layout is confirmed. It pauses while the tablet is locked. Disconnect turns it off. Touch, drags, other mice and non-adjacent layouts cannot trigger a local return.

## Optional stability check

Leave the two devices awake and connected until Flow Probe displays **30 min confirmed on one connection**. The timer advances with authenticated PC traffic and never adds separate connections together. Use **Copy summary** to include counters and the last issue. Report what happened to the pointer. No captures, keys or Windows settings files are needed.

Do not reset Windows Flow, remove a receiver, change pairings or install anything on the other computer. If Options+ offers only a reset or an existing host would have to be removed, stop the test.

## Disconnect and resume

- **Disconnect** ends the run. Changing apps, rotating the screen or switching Bluetooth hosts leaves the connected-device foreground service running. This cannot guarantee uninterrupted operation during deep sleep, network loss, force-stop or process termination.
- For a remembered PC the listener waits without a three-minute deadline and makes a directed discovery offer at most every 30 seconds while idle. Each connection uses a fresh handshake. Five unsuccessful attempts trigger a 30-second break. Transient socket errors use a bounded retry delay. First-time discovery still has a three-minute limit.
- After a process restart, return the mouse to **3** and tap **Reconnect Flow**. The name and PC fingerprint persist. The app reads the mouse again for each new run. There is no on-boot listener.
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

Registration is opt-in and limited to the configured personal PC and the verified mouse. Windows controls its saved Flow layout. The tablet proposes its own name only for an empty channel 3 row. It preserves existing PC rows, assigned keyboard channels, ordering and PC preferences. When Switch both and Keyboard Link are on and this keyboard reported channel 3, a compatible layout can receive a proposal for the missing tablet keyboard slot. The proposal leaves conflicting assignments alone. A conflicting name or removal marker prevents an update. A tablet return uses a separate local Bluetooth request for each selected device on PC 1. It does not send a reverse Flow packet. The Flow session never transfers the clipboard or files and never injects input. It cannot enforce settings or behaviour on Windows.

Flow uses Bluetooth Connect, Internet and a connected-device foreground service. Notifications are optional. Display over other apps is optional and used only for the visible return strip. The app does not request accessibility or keyboard monitoring. AndroidX declares a package-private receiver permission. The passive listener and offline test are separate. Directed UDP uses ports 59870 and 59871. TCP 59869 checks the source before reading application data. No outbound TCP connection or LAN-wide discovery broadcast is initiated. The saved fingerprint is derived from the host name, mouse selector and IP and does not independently prove PC identity.

The event journal stays in process memory until you copy, share or export it. It stores local profile settings and a peer fingerprint after receiving compatible PC settings. It clears the main session and key buffers on exit. Crypto providers and the Android runtime can retain internal copies. Keep the APK private because it includes 18 encrypted sample envelopes from the personal PC and a digest of the mouse selector.
