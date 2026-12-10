# WHOIS Lookup Module

Retrieves public domain registration data: registrar, creation/expiration dates, name servers, status. Uses the `python-whois` library, which speaks the WHOIS protocol directly (no system `whois` binary required).

## Usage
```bash
jlila51 whois lookup github.com
jlila51 whois lookup github.com --json
```

## From code
```python
from modules.whois_lookup.module import WhoisLookupModule

result = WhoisLookupModule().execute("github.com")
print(result.data["registrar"], result.data["days_until_expiration"])
```

## \u26a0\ufe0f Testing note
This module's automated tests use mocking rather than a live query, because the sandbox this project was built in blocks outbound connections to WHOIS servers (port 43). The code will work normally on any machine with regular internet access.

## Current limitations
- Default timeout is 10 seconds (the underlying library doesn't always respect it precisely)
- Some rare TLDs may return incomplete data (`python-whois` covers the common gTLDs well)
