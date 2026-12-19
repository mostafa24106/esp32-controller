# ESP Controller — preparation notes

Mostafa Wael Mourad and Mazen Elzyady registered as a pair. Confirm the final roster with the TA. Repository created, collaborator invited; acceptance pending confirmation. Windows 11 Pro, Thonny local interpreter, curl 8.23.0 and Git 2.56.1.windows.2 verified. No board tests or experiments recorded yet.

## Planned operation
The ESP32 hosts CN-TeamNN with WPA2 and DHCP. Two phones and a laptop reach its socket server on port 80. The board owns the LED state and the count since startup. Browsers request status periodically. The board checks each request against the IP/MAC information from its own access point, denies unknown devices, and logs decision, IP, MAC, path and status.

## Before coding
1. Clone the repository and configure each person's own Git identity. Confirm collaboration by reviewing a genuine change together.
2. Obtain team number and appointment date. Plan a demo within ten minutes.
3. Identify the exact board/module, GPIO 2 onboard LED, accessible GPIO 4 and compatible data cable.
4. Plug the board into USB. Record the Windows Device Manager port that disappears when unplugged. Select the corresponding ESP32 interpreter and port in Thonny.
5. Check the MicroPython banner and os.uname() on the board. If flashing is needed, select stable firmware 1.29.0 or newer matching that exact module. Record version and model before proceeding.

## Proposed ownership
Mostafa: LED, touch calibration, dashboard, filmed delay. Mazen: Wi-Fi, DHCP, sockets, access control and request logs. Both: agree API, integration, measurements, documentation and oral rehearsal. Confirm this split together.

## Evidence
Use docs/grading.md for tests and measurements/trials.csv for raw observations. Keep network credentials and personal device identifiers out of published evidence. Each teammate should review and commit their own work.
