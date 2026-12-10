# DNS Lookup Module

Resolves a domain's DNS records: A, AAAA, MX, TXT, NS, CNAME, SOA. If the target is an IP address, it performs a reverse DNS (PTR) lookup instead.

## Usage
```bash
jlila51 dns lookup github.com
jlila51 dns lookup github.com --json
jlila51 dns lookup 1.1.1.1
```

## From code
```python
from modules.dns_lookup.module import DnsLookupModule

result = DnsLookupModule().execute("github.com", record_types=["A", "MX"])
print(result.data["records"])
```

## Current limitations
- Fixed timeout per record type (configurable via `--timeout`)
- No DNSSEC validation yet
