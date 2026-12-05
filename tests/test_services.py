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

def test_unknown_service_keeps_its_own_prefix():
    import nmap_select
    port = {"port": 389, "protocol": "tcp", "service": "ldap", "product": "OpenLDAP",
            "version": "2.2.X - 2.3.X", "tunnel": "", "servicefp": "", "evidence": [], "done": set()}
    families = infer_families(port)
    assert [item["name"] for item in families] == ["ldap", "banner"]
    catalog, _ = nmap_select.load_catalog()
    ids = [row["script_id"] for row in nmap_select.pick_candidates(
        "ldap", 389, set(), catalog, None, 8, families=families)]
    assert "ldap-rootdse" in ids


def test_mqtt_port_gets_mqtt_scripts():
    port = {"port": 1883, "protocol": "tcp", "service": "mosquitto version 2.1.4", "product": "",
            "version": "", "tunnel": "", "servicefp": "", "evidence": [], "done": set()}
    assert infer_families(port)[0]["name"] == "mqtt"
