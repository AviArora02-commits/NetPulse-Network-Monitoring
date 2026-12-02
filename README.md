# NetPulse | Network Service Monitoring

A standalone Python networking project for troubleshooting explicitly configured services. No external dependencies; Python 3.10+.

## Run locally
Open two terminals in the project folder. In the first, run `python -m http.server 8000 --bind 127.0.0.1`. In the second:

```sh
python netpulse.py --rounds 3 --interval 5
python -m unittest discover -s tests -v
```

Stop the HTTP server with Ctrl+C and rerun the monitor to observe a failure. Edit `targets.json` to monitor services you own or have permission to test. Reports are saved as JSON and CSV. Do not publish sensitive hostnames or addresses.

## Architecture

```mermaid
flowchart LR
 A[Target configuration] --> B[Concurrent workers]
 B --> C[DNS resolution]
 C --> D[TCP connection attempts]
 D --> E[Optional HTTP request]
 E --> F[Health classification]
 F --> G[Console and JSON/CSV reports]
```

## Networking concepts
DNS maps a hostname to an IP address. TCP connection establishment tests whether a service accepts connections. HTTP adds application-layer verification; a successful TCP connection alone does not prove the application is healthy. The socket timeout limits individual connection attempts. UP means all TCP attempts succeeded and the optional HTTP request did not fail; DEGRADED means partial TCP success or HTTP failure; DOWN means no TCP success.

## Limitations
Connection timing includes name lookup and socket setup; it is not ICMP RTT. Failure percentage measures failed TCP attempts, not packet loss. System DNS resolution may exceed the configured socket timeout. HTTP follows redirects using Python defaults. Results reflect the monitor's vantage point, not global availability. This is a prototype, not a production monitoring platform.

## Validation
Tests cover local HTTP success, HTTP 503, TCP refusal, mocked DNS failure and report export. See TEST_RESULTS.txt for the actual test run. GitHub Actions is configured for future runs.

## Suggested personal exercise
Run the monitor on your computer, compare healthy and stopped services, then add a latency threshold and document your results. Initial implementation was AI-assisted; describe your own contributions accurately in applications.
