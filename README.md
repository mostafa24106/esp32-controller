# ESP Controller

CSEN B403 – Introduction to Communication Networks · Team 03

Mostafa Wael Mourad, Mazen Elzyady and Loai Syam

[Project report (PDF)](ESP-Controller-Report.pdf)

Team 03 built an offline ESP32 dashboard to control the GPIO 2 LED output and count touches on a GPIO 4 wire. We tested the output state with the external LED disconnected while awaiting a series resistor. The ESP32 owns the state. Every browser reads the same counter and LED output.

## Install on the Windows 11 ThinkPad
1. The team has verified Thonny, Git and curl. On another PC install Thonny from https://thonny.org/ using the Windows installer matching System Settings → System → About → System type. The installer includes desktop Python.
2. Clone the repository with `git clone https://github.com/mostafa24106/esp32-controller.git` and open the esp32-controller folder. Keep personalized config.py and real MAC addresses on your local computer and ESP32.
3. Confirm an ESP32 with native Wi-Fi, GPIO 4 capacitive touch and a controllable GPIO 2 LED. Identify the exact module and board revision. Connect a data USB cable and identify the COM port in Device Manager by unplugging/reconnecting. If no port appears, verify cable and identify the USB bridge before installing its manufacturer's driver.
4. In Thonny choose Run → Select interpreter → MicroPython (ESP32), then the board's COM port. Press Stop. In its Shell run import os followed by print(os.uname()). If firmware is absent/older than 1.29.0, use the interpreter's Install or update MicroPython option. Select the matching chip family, board variant and stable version 1.29.0 or newer; use the official firmware download for that board. Back up existing board files before flashing. For a confirmed standard WROOM board see https://micropython.org/download/ESP32_GENERIC/. Reconnect and verify version. Other chip variants require their own firmware.
5. Copy board/config_example.py to board/config.py. Set the two-digit team number to "03" and a private WPA2 passphrase. Initially leave ALLOWED_MACS empty. Plug the jumper into GPIO 4 and leave the other end free. Optional foil increases the touch area.
6. Thonny → View → Files. Open the local board folder and the MicroPython device root. Upload config.py and radio.py first (local file context menu → Upload to /). Open tests/diagnose.py locally and press F5 using the ESP32 interpreter. Record which output level lights the LED, baseline variation and touch deviation. Join the AP and compare the phone's network IP with the printed station tuple. Stop with Ctrl+C. If tuples lack IPs after DHCP assignment, check exact firmware/port and board; this implementation denies unidentified clients.
7. Update LED_ON_LEVEL, PRESS_PERCENT and RELEASE_PERCENT using the diagnostic. Compute 100 × abs(touched − baseline) / baseline. Set the press threshold above resting noise and below the smallest deliberate touch; set release above resting noise and below press. Confirm with real touches. Add each approved MAC to ALLOWED_MACS. Use uppercase colon-separated strings, e.g. a one-entry tuple ("02:00:00:00:00:01",) with your real value on the board. On iPhone choose Fixed or Off for this network's Private Wi-Fi Address; on Android choose Use device MAC. Verify the MAC the AP actually sees.
8. Upload these seven files individually to the device root: config.py, radio.py, hardware.py, service.py, server.py, index.html, and main.py last. Leave tests/, .gitignore and README on the laptop. Press the board RESET button or power cycle. Leave the touch wire untouched for the first second. Look for "Ready at http://192.168.4.1/". Open that address on an authorized device.
9. For the TA: join Wi-Fi, open the page, compare its denied MAC with the phone's network settings and serial log. Stop the running program via Thonny, add only that MAC (and the TA laptop's MAC if needed) to config.py, upload it, reset with the wire untouched, reconnect and refresh. Reboot starts a new counter. Registration is USB-only. Do this before timed touch trials. USB access is required for configuration; never put the password or personalized config in a public commit.

## Design and code map
- config_example.py defines the private settings template. main.py reads the dashboard once, initializes hardware and radio and enters the server loop at boot.
- radio.py configures CN-TeamNN, WPA2, AP-mode DHCP and 192.168.4.1; station mode is disabled. A phone may join and receive an IP while still receiving 403. The native v1.29.0 ESP32 port returns station tuples containing six MAC bytes and a string IP (or None). On ESP-hosted variants it can return only the MAC. Newer firmware still needs the diagnostic. Reference: https://github.com/micropython/micropython/blob/v1.29.0/ports/esp32/network_wlan.c
- server.py explicitly binds a TCP socket to port 80. Each pass accepts at most one client and gives every active client one nonblocking read or write. The loop sleeps 5 ms between passes and samples touch when its 100 ms deadline arrives. It supports eight active sockets and a six-device AP. Header limit 3072 bytes, body limit 256 bytes, absolute transaction deadline 3 seconds. A slow peer cannot monopolize the loop. Each connection carries one request; chunked bodies and persistent sessions are outside the project protocol.
- service.py reads the request line, headers and declared body length, then compares the socket peer IP with a fresh AP station snapshot. A unique known match on the allow-list permits routing. Missing or ambiguous matches get 403. MACs never come from the browser. The logger reports access decision separately from the result (e.g. ALLOW and 400 for bad JSON). Aborted connections have a transport diagnostic. A response interrupted during transmission is marked delivery-incomplete.
- hardware.py samples an untouched baseline, then tracks whether a finger is already held. A larger deviation records a touch; a smaller release threshold rearms the counter. LED commands set a level and repeated ON requests are idempotent.
- index.html bundles all HTML, CSS and JavaScript. One sequential fetch loop sends pending LED commands, then GET /api/status and periodically GET /api/clients. It waits 350 ms after completing each cycle so requests cannot pile up. A timeout ends a stalled fetch, displays an error and retries. The latency button takes ten separate status readings on the phone.
- API: GET /api/status → 200 {led,touches}; POST /api/led with {"state":"on"} or {"state":"off"} → 200 {led}; GET /api/clients → 200 list of {mac,ip,allowed}. Bad JSON/state → 400, denied or unknown client → 403, unsupported route/method → 404 for an authorized client. A pending DHCP address is JSON null.
- MAC allow-list limitations: private MAC rotation may lock out an approved phone; a MAC identifies an interface rather than the person using it; a copied address can undermine identity; replacing an interface requires re-registration. WPA2 protects joining the local network. HTTP is plaintext at the application layer.

## Verification and results
The report describes the bench setup, functional tests and measurement procedure. All three implementation branches were merged into main by commit `09af304`. Six host tests passed on that revision.

**Phone latency.** On the same phone, Measure 10 requests timed the full GET /api/status fetch and JSON read. All readings are in milliseconds.

| Phone distance | Ten readings (ms) | Mean (ms) |
| --- | --- | ---: |
| 1 m | 60, 58, 53, 56, 74, 138, 103, 93, 47, 49 | 73.1 |
| 4 m | 72, 1095, 73, 53, 49, 72, 53, 53, 54, 55 | 162.9 |

The 4 m mean was 89.8 ms higher. Nine of its readings were at most 73 ms. The cause of the single 1,095 ms delay is unknown.

**Touch timing.** We saw the counter update on the phone. The supplied recording shows the laptop screen. Its saved frame rate is 30 fps. Across ten visible events, estimated contact-to-display delays spanned 22, 34, 10, 12, 26, 12, 10, 4, 8 and 16 frames. The mean is 513.3 ms and the range is 133.3–1,133.3 ms. These laptop estimates include GPIO sampling (100 ms), dashboard polling (350 ms after the preceding cycle completes) and request processing. All ten laptop estimates were under two seconds. A video showing the wire and the phone screen is still needed for the graded phone metric.

**Live checks.** Phone-to-laptop synchronization and the on-screen counter worked. Verify the physical LED, two phones and a laptop together, cross-phone synchronization and timed counting, denied API access, rejection of an unknown LED state, serial log fields and TA registration during the demo. For the phone timing trial, film the wire and the phone counter together. For each of ten touches, calculate 1,000 × (first updated frame − first contact frame) / saved frames per second. Compare each result with 2,000 ms and report the mean alongside the 350 ms polling pause.


Run python tests/host_tests.py on a development laptop with Python 3. tests/micropython_smoke.py runs on the Unix build of MicroPython 1.29 from the project root. Optional browser regression: install Node, Playwright and its Chromium in a test environment, then run node tests/browser-test.js (set PYTHON to a Python 3 executable if needed). These tools are development-only.
