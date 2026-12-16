# Testing Flow Probe with Windows

1. Confirm that the Windows PC on channel 1 still uses the address configured at build time. Use a trusted home network. Close any other Flow Probe listener on the tablet. Keep other computers out of this test.
2. Install your signed APK. An in-place update requires the same signing certificate as the installed version. Keep the existing tablet name so Options+ can recognise the same entry.
3. With the mouse awake on tablet channel **3**, allow Nearby devices if asked. Tap **Reconnect mouse** if needed. Wait for **Ready on channel 3**. You can leave the keyboard where it is.
4. Tap **Connect to PC 1**. Wait for **Listening**. Switch the mouse to channel **1**, then open the mouse's Flow page on your personal PC. If necessary, use its usual search for another computer. A Bluetooth disconnect at this point is expected.
5. Keep Flow Probe visible. Watch for **PC layout includes this tablet**. If the tablet is available in Options+, try repositioning its screen. The app shows the order received from the PC. Keep the pointer away from screen edges during the test. The Windows app controls its own switching behaviour.
6. For the stability check, leave the two devices awake and connected until the app displays **30 min confirmed on one connection**. This check advances with verified PC traffic. It never adds separate connections together. If the message never appears, copy the counter block and the last issue. No capture, Windows settings file or private key is needed.

Do not reset Windows Flow, remove a receiver, change pairings or install anything on the other computer. If Options+ offers only a reset or an existing host would have to be removed, stop the test.

## Disconnect and resume

- **Disconnect** ends this run. Closing or leaving the screen also stops active mode. Android configuration changes such as a hardware keyboard change keep the worker alive.
- A dropped session returns to listening for up to three minutes and uses a new handshake. Reopen Flow search on PC 1 if needed. The app pauses after five unsuccessful connections. For a remembered PC it can reopen the ports after a temporary socket failure, up to three times.
- After restarting the app, put the mouse back on **3**, wait for the ready message and tap **Reconnect to PC 1**. Switch the mouse to **1** when listening. The name and a PC identity fingerprint persist. The app reads the mouse again for each new run. There is no unattended login, background service or on-boot listener.
- **Forget PC 1 on this tablet** requires a second tap while disconnected. It clears the saved fingerprint and unlocks the name. It leaves Windows settings and Bluetooth pairings intact. The tablet name remains until edited.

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
| Last issue, Frame, flags, part, bytes, kind | Stage and numeric format information for diagnosis. Kind 1 means connect, 2 means settings and 3 means an ignored device message |

If the PC shows the tablet but **Listed** stays at zero, try moving its tile once. Report whether the new position stays in place. The tablet appearing in discovery alone does not prove stable registration.

## Scope and privacy

Registration is opt-in and limited to the configured personal PC and the verified mouse. Windows controls its saved Flow layout. The tablet proposes its own name only for an empty channel 3 row. It preserves existing PC rows, the keyboard map, ordering and PC preferences. A conflicting name or removal marker prevents an update. The client has no clipboard, file-transfer, input-injection or host-switching handler. It cannot enforce settings or behaviour on Windows.

The Android app uses only BLUETOOTH_CONNECT and INTERNET. The passive listener and offline packet test remain available. Active discovery uses directed replies on UDP 59870 and 59871. The TCP listener on 59869 checks the source before reading application data. Connections from other addresses are closed. No outbound TCP connection or LAN-wide discovery broadcast is initiated. The IP filter and stored fingerprint help restrict matching. The fingerprint is derived from a host name, mouse selector and IP and is not an independent proof of PC identity.

The app keeps its diagnostic text in process memory. It stores the local tablet name and a fingerprint after receiving compatible PC settings. It clears the main session and key buffers on exit. Crypto providers and the Android runtime can retain internal copies. Keep the APK private because it includes 18 encrypted sample envelopes from the personal PC and a digest of the mouse selector.
