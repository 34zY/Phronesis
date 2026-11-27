from nseft.services import infer_families


def test_http_on_port_53_adds_http_family():
    families = infer_families({
        "port": 53, "protocol": "tcp", "service": "domain",
        "product": "nginx", "version": "1.26.3", "tunnel": "",
        "servicefp": "", "evidence": ["http/1.1 200 ok", "server: nginx"],
        "done": set(),
    })
    names = [item["name"] for item in families]
    assert names[0] == "http"
    assert "domain" in names


def test_plain_dns_on_port_53_stays_dns():
    families = infer_families({
        "port": 53, "protocol": "udp", "service": "domain",
        "product": "ISC BIND", "version": "9.18", "tunnel": "",
        "servicefp": "", "evidence": ["dns query"], "done": set(),
    })
    names = [item["name"] for item in families]
    assert "domain" in names
    assert "http" not in names


def test_ssl_tunnel_adds_https():
    families = infer_families({
        "port": 8443, "protocol": "tcp", "service": "http", "product": "nginx",
        "version": "", "tunnel": "ssl", "servicefp": "", "evidence": [], "done": set(),
    })
    assert any(item["name"] == "https" for item in families)