# SSL/TLS Certificate Checker

Connects to a host on a given port (443 by default) and retrieves its certificate: Subject, Issuer, SANs, validity window, days remaining, and whether the chain actually validates — with findings raised when the certificate is expired, expiring soon, or does not validate.

The certificate is read *without* verification first and parsed with `cryptography`, then a second handshake checks validity. That is why an expired or self-signed certificate produces findings instead of just an error.

## Usage
```bash
jlila51 ssl check github.com
jlila51 ssl check github.com --port 443 --json
jlila51 ssl check localhost --port 8443      # single-label hosts and internal names work too
```

## From code
```python
from modules.ssl_checker.module import SslCheckerModule

result = SslCheckerModule().execute("github.com")
print(result.data["days_remaining"], result.data["verified"])
```

## Data keys
`subject`, `issuer`, `not_before`, `not_after`, `days_remaining`, `subject_alt_names`, `serial_number`, `signature_algorithm`, `verified`, `verification_error`.

## Notes
- IP targets are accepted. A certificate verified against an IP usually fails hostname validation, and that is reported honestly as `verified: false` with the reason, rather than hidden.
- A host that presents no certificate at all is a failure (`success: false`), not a silent pass.
