# Port Scanner Module

A TCP-connect scan (like `nmap -sT`) -- no raw sockets, no SYN scanning. Scans a curated list of 24 common ports by default, and reports which ones are open along with a best-guess service name.

## \u26a0\ufe0f Responsible use
Only use this against systems you own or are authorized to test.

## Usage
```bash
jlila51 network scan 127.0.0.1
jlila51 network scan example.com --ports "22,80,443"
jlila51 network scan example.com --ports "1-1024" --concurrency 100 --json
```

## From code
```python
from modules.port_scanner.module import PortScannerModule

result = PortScannerModule().execute("127.0.0.1", ports=[22, 80, 443], timeout=1.0)
print(result.data["open_ports"])
```

## Current limitations
- Concurrency capped at 100 workers (to keep this an auditing tool, not an accidental flood/DoS tool)
- No real banner grabbing yet (service name is a lookup table guess, or `socket.getservbyport`)
