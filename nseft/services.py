"""Evidence-based service family inference for non-default ports."""
import re

SERVICE_FAMILIES = {
    "http": "http", "https": "https", "http-alt": "http", "http-proxy": "http",
    "ssl/http": "https", "ssh": "ssh", "ftp": "ftp", "smtp": "smtp", "pop3": "pop3",
    "imap": "imap", "redis": "redis", "mysql": "mysql", "postgresql": "postgresql",
    "memcached": "memcached", "domain": "domain", "dns": "dns", "snmp": "snmp",
    "mongodb": "mongodb", "microsoft-ds": "microsoft-ds", "netbios-ssn": "microsoft-ds",
}
PORT_FAMILIES = {80: "http", 443: "https", 8000: "http", 8080: "http",
                 8443: "https", 5000: "http", 9000: "http", 6379: "redis",
                 3306: "mysql", 5432: "postgresql", 11211: "memcached",
                 27017: "mongodb", 53: "domain", 161: "snmp", 445: "microsoft-ds",
                 1883: "mqtt"}

PRODUCT_PATTERNS = (
    (re.compile(r"nginx|apache|httpd|tomcat|jetty|gunicorn|werkzeug|caddy|traefik|lighttpd|iis|openresty", re.I), "http", 5),
    (re.compile(r"openssh", re.I), "ssh", 5),
    (re.compile(r"vsftpd|proftpd|pure-ftpd", re.I), "ftp", 5),
    (re.compile(r"postfix|exim|sendmail|smtpd", re.I), "smtp", 5),
    (re.compile(r"bind|nsd|powerdns|unbound|dnsmasq", re.I), "domain", 5),
    (re.compile(r"redis", re.I), "redis", 5),
    (re.compile(r"mysql|mariadb", re.I), "mysql", 5),
    (re.compile(r"postgres", re.I), "postgresql", 5),
    (re.compile(r"memcached", re.I), "memcached", 5),
    (re.compile(r"mongo", re.I), "mongodb", 5),
    (re.compile(r"samba|microsoft-ds", re.I), "microsoft-ds", 5),
    (re.compile(r"net-snmp|snmp", re.I), "snmp", 5),
)

EVIDENCE_PATTERNS = (
    (re.compile(r"(?i)\bHTTP/\d|(?:^|\s)server:\s|content-type:|<!doctype|<html", re.M), "http", 4),
    (re.compile(r"(?i)\bSSH-2\.0|openssh", re.M), "ssh", 4),
    (re.compile(r"(?i)\b220.{0,40}(?:ftp|vsftpd|proftpd)", re.M), "ftp", 4),
    (re.compile(r"(?i)\b220.{0,40}(?:smtp|esmtp|postfix|exim)", re.M), "smtp", 4),
    (re.compile(r"(?i)redis_version|\bredis\b", re.M), "redis", 4),
    (re.compile(r"(?i)mysql_native_password|mariadb", re.M), "mysql", 4),
    (re.compile(r"(?i)postgresql", re.M), "postgresql", 4),
    (re.compile(r"(?i)cname|dns|bind", re.M), "domain", 3),
    (re.compile(r"(?i)memcached", re.M), "memcached", 4),
    (re.compile(r"(?i)mongodb", re.M), "mongodb", 4),
    (re.compile(r"(?i)samba|smb", re.M), "microsoft-ds", 4),
    (re.compile(r"(?i)snmp", re.M), "snmp", 4),
)


def _add(scores, family, weight, reason):
    if family not in scores:
        scores[family] = {"score": 0, "reasons": []}
    scores[family]["score"] += weight
    if reason not in scores[family]["reasons"]:
        scores[family]["reasons"].append(reason)


def infer_families(port):
    """Return ordered families with additive evidence and reasons."""
    scores = {}
    service = (port.get("service") or "").lower()
    if service in SERVICE_FAMILIES:
        _add(scores, SERVICE_FAMILIES[service], 3, f"service:{service}")
    if port.get("port") in PORT_FAMILIES:
        _add(scores, PORT_FAMILIES[port["port"]], 2, f"port:{port['port']}")
    if port.get("product"):
        for pattern, family, weight in PRODUCT_PATTERNS:
            if pattern.search(port["product"]):
                _add(scores, family, weight, f"product:{port['product']}")
                if family == "http" and service not in ("http", "https"):
                    _add(scores, "http", 1, "product-http-on-other-service")
    if port.get("version"):
        for pattern, family, weight in PRODUCT_PATTERNS:
            if pattern.search(port["version"]):
                _add(scores, family, 2, f"version:{port['version']}")
    if port.get("tunnel") == "ssl":
        _add(scores, "https", 5, "tunnel:ssl")
    if port.get("servicefp"):
        for pattern, family, weight in EVIDENCE_PATTERNS:
            if pattern.search(port["servicefp"]):
                _add(scores, family, weight, "servicefp")
    evidence = " \n ".join(port.get("evidence") or [])
    if evidence:
        for pattern, family, weight in EVIDENCE_PATTERNS:
            if pattern.search(evidence):
                _add(scores, family, weight, "findings")
    for script_id in (port.get("done") or set()):
        prefix = script_id.split("-", 1)[0]
        family = {"ssl": "https", "dns": "domain", "smb": "microsoft-ds",
                  "http": "http", "ssh": "ssh", "ftp": "ftp", "smtp": "smtp",
                  "redis": "redis", "mysql": "mysql", "pgsql": "postgresql",
                  "memcached": "memcached", "mongodb": "mongodb", "snmp": "snmp"}.get(prefix)
        if family:
            _add(scores, family, 2, f"done:{script_id}")
    result = [{"name": name, "score": values["score"], "reasons": values["reasons"]}
              for name, values in scores.items() if values["score"] > 0]
    result.sort(key=lambda item: (-item["score"], item["name"]))
    if not result:
        # Unknown service: keep its own script prefix (ldap -> ldap-rootdse), as pick_candidates does without families.
        token = service.split("-")[0].split()[0] if service.strip() else ""
        result = [{"name": token, "score": 1, "reasons": ["fallback:service"]}] if token else []
        result.append({"name": "banner", "score": 1, "reasons": ["fallback"]})
    return result