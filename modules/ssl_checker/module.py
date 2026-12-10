"""
Jlila51 — SSL/TLS Certificate Checker
=========================================
Connects to a host on a given port (default 443), retrieves the
presented X.509 certificate, and reports subject, issuer, validity
window, days-until-expiry, Subject Alternative Names, and whether the
certificate actually validates against the system trust store.

Why the certificate is fetched without verification and *then* checked:
an earlier version opened a single verifying handshake, so any certificate
that failed validation (expired, self-signed, wrong hostname, incomplete
chain) aborted the handshake and the module could only report "could not
retrieve certificate". That made the "Certificate has expired" finding
unreachable -- the exact case a certificate checker exists for. The peer
certificate is now read in binary form and parsed with `cryptography`, and
validation is reported separately as `verified` / `verification_error`.
"""

from __future__ import annotations

import socket
import ssl
from typing import Any

from cryptography import x509
from cryptography.x509.oid import NameOID

from core.module_base import ModuleBase, ModuleResult
from utils.time_utils import utcnow
from utils.validators import is_valid_hostname, is_valid_ip, normalize_host_from_url

_NAME_OIDS: dict[x509.ObjectIdentifier, str] = {
    NameOID.COMMON_NAME: "commonName",
    NameOID.ORGANIZATION_NAME: "organizationName",
    NameOID.ORGANIZATIONAL_UNIT_NAME: "organizationalUnitName",
    NameOID.COUNTRY_NAME: "countryName",
    NameOID.STATE_OR_PROVINCE_NAME: "stateOrProvinceName",
    NameOID.LOCALITY_NAME: "localityName",
    NameOID.EMAIL_ADDRESS: "emailAddress",
}


def _name_dict(name: x509.Name) -> dict[str, str]:
    """Render an X.509 name using the same keys the stdlib `ssl` module uses."""
    rendered: dict[str, str] = {}
    for attribute in name:
        key = _NAME_OIDS.get(attribute.oid, attribute.oid.dotted_string)
        rendered[key] = str(attribute.value)
    return rendered


class SslCheckerModule(ModuleBase):
    name = "ssl_checker"
    description = "Retrieves and analyzes the SSL/TLS certificate presented by a host."
    version = "1.0.0"
    category = "ssl"

    def validate_target(self, target: str) -> bool:
        host = normalize_host_from_url(target)
        return is_valid_hostname(host) or is_valid_ip(host)

    def run(self, target: str, **options: Any) -> ModuleResult:
        host = normalize_host_from_url(target)
        port = int(options.get("port", 443))
        timeout = float(options.get("timeout", 6.0))

        result = ModuleResult(module_name=self.name, target=target, success=True)

        try:
            der = self._fetch_certificate_der(host, port, timeout)
        except OSError as exc:
            # Covers socket.timeout, socket.gaierror, ConnectionRefusedError,
            # and ssl.SSLError -- all of which are OSError subclasses.
            result.success = False
            result.errors.append(f"Could not retrieve certificate: {exc}")
            return result

        try:
            cert = x509.load_der_x509_certificate(der)
        except ValueError as exc:
            result.success = False
            result.errors.append(f"Could not parse the presented certificate: {exc}")
            return result

        not_before = cert.not_valid_before_utc
        not_after = cert.not_valid_after_utc
        days_remaining = (not_after - utcnow()).days

        try:
            san_extension = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName)
            raw_sans = san_extension.value.get_values_for_type(x509.DNSName)
        except x509.ExtensionNotFound:
            raw_sans = []
        # `cryptography` returns plain strings for DNSName values.
        sans = [entry if isinstance(entry, str) else entry.value for entry in raw_sans]

        verified, verification_error = self._verify_chain(host, port, timeout)

        result.data.update(
            {
                "subject": _name_dict(cert.subject),
                "issuer": _name_dict(cert.issuer),
                "not_before": not_before.isoformat(),
                "not_after": not_after.isoformat(),
                "days_remaining": days_remaining,
                "subject_alt_names": sans,
                "serial_number": format(cert.serial_number, "x"),
                "signature_algorithm": getattr(
                    cert.signature_algorithm_oid,
                    "_name",
                    cert.signature_algorithm_oid.dotted_string,
                ),
                "verified": verified,
                "verification_error": verification_error,
            }
        )

        if days_remaining < 0:
            result.findings.append({"title": "Certificate has expired", "risk": "critical"})
        elif days_remaining < 15:
            result.findings.append(
                {"title": "Certificate expires in under 15 days", "risk": "high"}
            )
        elif days_remaining < 30:
            result.findings.append(
                {"title": "Certificate expires in under 30 days", "risk": "medium"}
            )

        if not verified:
            result.findings.append(
                {
                    "title": "Certificate chain does not validate",
                    "risk": "high",
                    "detail": verification_error or "Verification failed",
                }
            )

        return result

    @staticmethod
    def _fetch_certificate_der(host: str, port: int, timeout: float) -> bytes:
        """
        Read the peer certificate as DER without validating it.

        Validation is deliberately skipped here so expired/self-signed/mismatched
        certificates can still be inspected; `_verify_chain` reports validity
        separately.
        """
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        with (
            socket.create_connection((host, port), timeout=timeout) as sock,
            context.wrap_socket(sock, server_hostname=host) as tls_sock,
        ):
            der = tls_sock.getpeercert(binary_form=True)
        if not der:
            raise ssl.SSLError("The peer did not present a certificate")
        return der

    @staticmethod
    def _verify_chain(host: str, port: int, timeout: float) -> tuple[bool, str | None]:
        """Attempt a normally-verified handshake and report the outcome."""
        context = ssl.create_default_context()
        try:
            with (
                socket.create_connection((host, port), timeout=timeout) as sock,
                context.wrap_socket(sock, server_hostname=host),
            ):
                return True, None
        except ssl.SSLCertVerificationError as exc:
            reason = getattr(exc, "verify_message", None) or str(exc)
            return False, f"Certificate verification failed: {reason}"
        except OSError as exc:
            return False, f"Could not complete a verifying handshake: {exc}"
