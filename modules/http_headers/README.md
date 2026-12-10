# HTTP Security Headers Analyzer

Fetches response headers for any URL or domain and evaluates the presence of key security headers: HSTS, CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy.

## Usage
```bash
jlila51 http headers github.com
jlila51 http headers https://example.com --json
```

## From code
```python
from modules.http_headers.module import HttpHeadersModule

result = HttpHeadersModule().execute("github.com")
for finding in result.findings:
    print(finding["risk"], finding["title"])
```

## Current limitations
- Follows redirects automatically (`follow_redirects=True`)
- Does not yet parse CSP content itself (only checks presence)
