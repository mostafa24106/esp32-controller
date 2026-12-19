# Evaluation plan
Every row starts unverified. Record actual results and evidence after testing.

| Points | Demonstration | Actual result |
|---:|---|---|
| 2 | Two phones join WPA2 CN-TeamNN and receive DHCP addresses | |
| 2 | Two phones and laptop access server concurrently | |
| 2 | Interrupt an incomplete TCP request; next client still receives status | |
| 2 | Open local mobile dashboard offline at http://192.168.4.1/ | |
| 2 | Both power buttons switch physical LED and displayed state | |
| 3 | Individual touches count once within 2 s; holding counts once until release | |
| 2 | Changes on one phone appear on the other | |
| 1 | Invalid JSON or state gives 400; unsupported path or method gives 404 | |
| 1 | Unregistered phone gets 403 page showing its MAC when known | |
| 1 | Unregistered API client receives 403; unknown MAC denied | |
| 1 | Register TA phone live and demonstrate access | |
| 2 | README explains Wi-Fi/WPA2, IP/DHCP, TCP server loop and HTTP/JSON design | |
| 2 | README explains IP/MAC allow-list and three limitations (changing private addresses, identity tied to device, MACs can be copied) | |
| 2 | Report measured phone latency and filmed touch delay, with averages and comparisons | |
| 1 | Organized repository and reproducible setup README | |

Live rows sum to 19; brief prints 20. Code/documentation rows separately sum to 7.
Also verify GET /api/status returns led and touches; POST /api/led returns updated led; GET /api/clients lists mac, ip and allowed. Compare table with actual associated devices. Verify serial decision, IP, MAC, path and HTTP status for each request. Test reboot and refresh. Prepare README and PDF, attend booked demo, and rehearse each member's individual explanation.
