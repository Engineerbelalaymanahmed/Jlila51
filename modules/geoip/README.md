# GeoIP Lookup Module

Resolves the approximate geolocation and network ownership (ISP/ASN) of an IP or domain, via [ip-api.com](https://ip-api.com) (free, no API key, 45 requests/minute limit).

## Usage
```bash
jlila51 geoip lookup 8.8.8.8
jlila51 geoip lookup github.com --json
jlila51 geoip lookup 8.8.8.8 --no-cache
```

## From code
```python
from modules.geoip.module import GeoIpModule

result = GeoIpModule().execute("8.8.8.8")
print(result.data["country"], result.data["isp"])
```

## \u26a0\ufe0f Testing note
This module's automated tests use mocking rather than a live query, because the sandbox this project was built in blocks outbound connections to `ip-api.com`. The code will work normally on any machine with regular internet access.

## Current limitations
- Depends on a free third-party service (rate-limited) -- fine for personal use, not for heavy production load
- An offline alternative (MaxMind GeoLite2) is on the roadmap for a future phase
- Caching (Phase 4) is opt-in via the `cache=` option / `--no-cache` CLI flag
