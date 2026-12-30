"""IPScope (engine): a report from a single lead — IPv4/IPv6, domain, URL, e-mail or AS number.

Sources without keys:
  DNS over DoH (Cloudflare, Google fallback) — also works through proxy/Tor, without DNS leaks;
  RDAP (rdap.org: domain, IP, AS); RIPEstat (prefix, AS, abuse contact, MaxMind GeoLite geolocation);
  Shodan InternetDB (ports, CVE, tags); ipwho.is (geolocation, ASN); Tor Onionoo (is it a Tor relay);
  crt.sh (subdomains from Certificate Transparency); Cloudflare ranges (is the address behind Cloudflare).
Sources with keys (Credential Manager, group ipscope): ABUSEIPDB_KEY, VT_KEY; GreyNoise community without a key
  or with GREYNOISE_KEY.

Output: JSON with target/type/sections plus the lists `findings` (source, field, value) and `relations`
(from, relation, to, source) — the first is shown as a table in the HUB, the second feeds the case graph.
Every source has its own timeout; a failing source does not stop the report.
"""
from __future__ import annotations

import concurrent.futures as cf
import ipaddress
import json
import os
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request

UA = "AKITA/0.1 IPScope (+research)"
TIMEOUT = 15


# ------------------------------------------------------------------ HTTP
def _opener():
    ctx = ssl.create_default_context()
    if os.environ.get("AKITA_PROXY", "").startswith("socks5"):
        return urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx))
    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))


def get_json(url: str, headers: dict | None = None, timeout: int = TIMEOUT):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json", **(headers or {})})
    try:
        with _opener().open(req, timeout=timeout) as r:
            return json.loads(r.read(5_000_000) or b"null")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def get_text(url: str, timeout: int = TIMEOUT) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with _opener().open(req, timeout=timeout) as r:
        return r.read(2_000_000).decode("utf-8", "replace")


# ------------------------------------------------------------------ lead classification
def classify(raw: str) -> tuple[str, str]:
    s = raw.strip()
    if re.fullmatch(r"(?i)AS\d{1,10}", s):
        return "asn", s.upper()
    if "@" in s and re.fullmatch(r"[^@\s]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", s):
        return "email", s.lower()
    if re.match(r"(?i)^https?://", s):
        s = urllib.parse.urlsplit(s).hostname or ""
    try:
        ip = ipaddress.ip_address(s.strip("[]"))
        return ("ipv4" if ip.version == 4 else "ipv6"), str(ip)
    except ValueError:
        pass
    if re.fullmatch(r"(?=.{1,253}$)([A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,63}\.?", s):
        return "domain", s.lower().rstrip(".")
    raise SystemExit(f"Lead not recognised: {raw!r} (expected IP, domain, URL, e-mail or ASxxxx)")


# ------------------------------------------------------------------ DNS over DoH
DOH = ["https://cloudflare-dns.com/dns-query", "https://dns.google/resolve"]


def doh(name: str, rtype: str) -> list[str]:
    last = None
    for base in DOH:
        try:
            d = get_json(f"{base}?name={urllib.parse.quote(name)}&type={rtype}", {"Accept": "application/dns-json"})
            return [a["data"].strip('"') if rtype == "TXT" else a["data"].rstrip(".")
                    for a in (d or {}).get("Answer", []) if a.get("type") == {"A": 1, "AAAA": 28, "MX": 15, "NS": 2,
                                                                               "TXT": 16, "CNAME": 5, "PTR": 12,
                                                                               "SOA": 6, "CAA": 257}[rtype]]
        except Exception as e:  # fallback resolver
            last = e
    raise RuntimeError(f"DoH unavailable: {last}")


def ptr_name(ip: str) -> str:
    return ipaddress.ip_address(ip).reverse_pointer


# ------------------------------------------------------------------ sources
class Report:
    def __init__(self, trop: str, kind: str):
        self.trop, self.kind = trop, kind
        self.sections: dict[str, object] = {}
        self.findings: list[dict] = []
        self.relations: list[dict] = []
        self.errors: dict[str, str] = {}
        self.timing: dict[str, float] = {}

    def f(self, source: str, field: str, value) -> None:
        if value in (None, "", [], {}):
            return
        if isinstance(value, (list, tuple)):
            value = ", ".join(str(x) for x in value)
        self.findings.append({"source": source, "field": field, "value": str(value)})

    def rel(self, a: str, r: str, b: str, source: str) -> None:
        if a and b:
            self.relations.append({"from": a, "relation": r, "to": b, "source": source})


def src_dns(rep: Report, host: str) -> None:
    out = {}
    for t in ("A", "AAAA", "CNAME", "MX", "NS", "TXT", "CAA", "SOA"):
        try:
            out[t] = doh(host, t)
        except Exception as e:
            out[t] = {"error": str(e)}
    rep.sections["dns"] = out
    for t, v in out.items():
        if isinstance(v, list) and v:
            rep.f("DNS (DoH)", t, v)
            for x in v:
                if t in ("A", "AAAA"):
                    rep.rel(host, "points to", x, "DNS")
                elif t == "MX":
                    rep.rel(host, "mail", x.split()[-1], "DNS")
                elif t == "NS":
                    rep.rel(host, "name server", x, "DNS")
                elif t == "CNAME":
                    rep.rel(host, "alias", x, "DNS")
    txt = out.get("TXT") if isinstance(out.get("TXT"), list) else []
    spf = [x for x in txt if x.lower().startswith("v=spf1")]
    rep.f("DNS (DoH)", "SPF", spf)
    try:
        dmarc = [x for x in doh("_dmarc." + host, "TXT") if x.lower().startswith("v=dmarc1")]
        rep.sections["dmarc"] = dmarc
        rep.f("DNS (DoH)", "DMARC", dmarc or "no DMARC record")
    except Exception:
        pass
    ids = []
    for x in txt:
        m = re.match(r"(google-site-verification|facebook-domain-verification|MS|apple-domain-verification|"
                     r"atlassian-domain-verification|yandex-verification|stripe-verification)[=:]\s*(\S+)", x, re.I)
        if m:
            ids.append(f"{m.group(1)}={m.group(2)}")
    rep.f("DNS (DoH)", "verification identifiers (TXT)", ids)


def src_ptr(rep: Report, ip: str) -> None:
    names = doh(ptr_name(ip), "PTR")
    rep.sections["ptr"] = names
    rep.f("DNS (DoH)", "PTR (reverse name)", names or "none")
    for n in names:
        rep.rel(ip, "reverse name", n, "DNS PTR")


def src_rdap(rep: Report, kind: str, value: str) -> None:
    path = {"domain": "domain", "ipv4": "ip", "ipv6": "ip", "asn": "autnum"}[kind]
    v = value[2:] if kind == "asn" else value
    d = get_json(f"https://rdap.org/{path}/{urllib.parse.quote(v)}")
    if not d and kind == "domain" and v.count(".") >= 2:
        # subdomain: RDAP only knows registered domains — try progressively shorter names
        parts = v.split(".")
        for i in range(1, len(parts) - 1):
            cand = ".".join(parts[i:])
            d = get_json(f"https://rdap.org/domain/{urllib.parse.quote(cand)}")
            if d:
                rep.f("RDAP", "registered domain", cand)
                break
    if not d:
        rep.f("RDAP", "result", "no record")
        return
    ev = {e.get("eventAction"): e.get("eventDate") for e in d.get("events", [])}
    ents = []
    for e in d.get("entities", []):
        name = None
        vc = e.get("vcardArray") or []
        for item in (vc[1] if len(vc) > 1 and isinstance(vc[1], list) else []):
            if isinstance(item, list) and len(item) > 3 and item[0] in ("fn", "org") and item[3]:
                name = item[3] if isinstance(item[3], str) else " ".join(map(str, item[3]))
        ents.append({"role": ",".join(e.get("roles", [])), "handle": e.get("handle"), "name": name})
    rep.sections["rdap"] = {"handle": d.get("handle"), "name": d.get("name"), "status": d.get("status"),
                            "events": ev, "entities": ents, "country": d.get("country"),
                            "range": [d.get("startAddress"), d.get("endAddress")] if d.get("startAddress") else None,
                            "nameservers": [n.get("ldhName") for n in d.get("nameservers", [])]}
    rep.f("RDAP", "name / network", d.get("name") or d.get("ldhName"))
    rep.f("RDAP", "status", d.get("status"))
    for k, lab in (("registration", "registration"), ("expiration", "expiration"), ("last changed", "last changed")):
        rep.f("RDAP", lab, ev.get(k))
    if d.get("startAddress"):
        rep.f("RDAP", "range", f"{d.get('startAddress')} – {d.get('endAddress')}")
    rep.f("RDAP", "country", d.get("country"))
    for e in ents:
        rep.f("RDAP", f"entity ({e['role']})", " · ".join(x for x in (e["name"], e["handle"]) if x))
        if e["name"]:
            rep.rel(value, e["role"] or "entity", e["name"], "RDAP")


def src_ripe(rep: Report, ip_or_asn: str, kind: str, tag: str = "") -> None:
    base = "https://stat.ripe.net/data"
    sec = {}
    if kind in ("ipv4", "ipv6"):
        ni = (get_json(f"{base}/network-info/data.json?resource={ip_or_asn}") or {}).get("data", {})
        sec["prefix"], sec["asns"] = ni.get("prefix"), ni.get("asns")
        rep.f("RIPEstat", "prefix" + tag, ni.get("prefix"))
        for a in ni.get("asns", []):
            rep.rel(ip_or_asn, "in AS", f"AS{a}", "RIPEstat")
        geo = (get_json(f"{base}/maxmind-geo-lite/data.json?resource={ip_or_asn}") or {}).get("data", {})
        locs = [loc for r in geo.get("located_resources", []) for loc in r.get("locations", [])]
        locs = [x for x in locs if (x.get("country") not in (None, "", "?")) or x.get("latitude") or x.get("longitude")]
        if locs:
            l0 = locs[0]
            sec["geo"] = l0
            rep.f("RIPEstat (GeoLite)", "location" + tag, ", ".join(str(x) for x in (l0.get("city"), l0.get("country")) if x))
            if l0.get("latitude") or l0.get("longitude"):
                rep.f("RIPEstat (GeoLite)", "coordinates" + tag, f"{l0.get('latitude')}, {l0.get('longitude')}")
        asns = ni.get("asns", [])
    else:
        asns = [ip_or_asn[2:]]
    for a in asns[:3]:
        ov = (get_json(f"{base}/as-overview/data.json?resource=AS{a}") or {}).get("data", {})
        rep.f("RIPEstat", f"AS{a}" + tag, ov.get("holder"))
        sec.setdefault("as", {})[f"AS{a}"] = ov.get("holder")
        if kind == "asn":
            pf = (get_json(f"{base}/announced-prefixes/data.json?resource=AS{a}") or {}).get("data", {})
            prefixes = [p["prefix"] for p in pf.get("prefixes", [])]
            sec["prefixes"] = prefixes
            rep.f("RIPEstat", "announced prefixes", f"{len(prefixes)}: " + ", ".join(prefixes[:20]) + (" …" if len(prefixes) > 20 else ""))
    ab = (get_json(f"{base}/abuse-contact-finder/data.json?resource={ip_or_asn}") or {}).get("data", {})
    rep.f("RIPEstat", "abuse contact" + tag, ab.get("abuse_contacts"))
    sec["abuse"] = ab.get("abuse_contacts")
    rep.sections["ripestat"] = sec


def src_internetdb(rep: Report, ip: str) -> None:
    d = get_json(f"https://internetdb.shodan.io/{ip}")
    if not d:
        rep.f("Shodan InternetDB", "result", "no data about this address")
        return
    rep.sections["internetdb"] = d
    rep.f("Shodan InternetDB", "open ports", d.get("ports"))
    rep.f("Shodan InternetDB", "hostnames", d.get("hostnames"))
    rep.f("Shodan InternetDB", "tags", d.get("tags"))
    rep.f("Shodan InternetDB", "vulnerabilities (CVE)", d.get("vulns"))
    rep.f("Shodan InternetDB", "CPE", d.get("cpes"))
    for h in d.get("hostnames", []):
        rep.rel(ip, "hostname", h, "Shodan InternetDB")


def src_ipwho(rep: Report, ip: str) -> None:
    d = get_json(f"https://ipwho.is/{ip}")
    if not d or not d.get("success", True):
        rep.f("ipwho.is", "result", (d or {}).get("message", "none"))
        return
    con = d.get("connection", {})
    rep.sections["ipwho"] = {k: d.get(k) for k in ("country", "region", "city", "latitude", "longitude", "type")} | {"connection": con}
    rep.f("ipwho.is", "location", ", ".join(x for x in (d.get("city"), d.get("region"), d.get("country")) if x))
    rep.f("ipwho.is", "coordinates", f"{d.get('latitude')}, {d.get('longitude')}")
    rep.f("ipwho.is", "operator", " · ".join(str(x) for x in (con.get("isp"), con.get("org"), f"AS{con.get('asn')}" if con.get("asn") else None) if x))


def src_tor(rep: Report, ip: str) -> None:
    d = get_json(f"https://onionoo.torproject.org/details?search={ip}&fields=nickname,fingerprint,flags,running,or_addresses,exit_addresses,last_seen")
    relays = (d or {}).get("relays", [])
    rep.sections["tor"] = relays
    if not relays:
        rep.f("Tor Onionoo", "Tor relay", "no (not in the relay directory)")
    for r in relays:
        exit_ = "Exit" in (r.get("flags") or [])
        rep.f("Tor Onionoo", "Tor relay", f"{r.get('nickname')} ({'exit' if exit_ else 'middle'}, "
                                          f"{'running' if r.get('running') else 'inactive'}, last seen {r.get('last_seen')})")
        rep.rel(ip, "Tor relay", r.get("nickname", "?"), "Onionoo")


_CF: list | None = None


def src_cloudflare(rep: Report, ips: list[str]) -> None:
    global _CF
    if _CF is None:
        _CF = [ipaddress.ip_network(x.strip()) for u in ("https://www.cloudflare.com/ips-v4/", "https://www.cloudflare.com/ips-v6/")
               for x in get_text(u).split() if x.strip()]
    hits = [ip for ip in ips if any(ipaddress.ip_address(ip) in n for n in _CF if n.version == ipaddress.ip_address(ip).version)]
    rep.sections["cloudflare"] = hits
    rep.f("Cloudflare ranges", "behind Cloudflare proxy", ("yes: " + ", ".join(hits)) if hits else "no")


def src_crtsh(rep: Report, domain: str) -> None:
    req = urllib.request.Request("https://crt.sh/?output=json&q=" + urllib.parse.quote("%." + domain), headers={"User-Agent": UA})
    with _opener().open(req, timeout=60) as r:
        rows = json.loads(r.read(20_000_000) or b"[]")
    names = sorted({n.strip().lower().lstrip("*.") for x in rows for n in str(x.get("name_value", "")).split("\n")
                    if n.strip() and "@" not in n})
    issuers = sorted({m.group(1).strip('" ') for x in rows
                      if (m := re.search(r"O=(\"[^\"]+\"|[^,]+)", str(x.get("issuer_name", ""))))})
    rep.sections["crtsh"] = {"certificates": len(rows), "names": names, "issuers": issuers}
    rep.f("crt.sh", "certificates", len(rows))
    rep.f("crt.sh", "subdomains", f"{len(names)}: " + ", ".join(names[:40]) + (" …" if len(names) > 40 else ""))
    rep.f("crt.sh", "issuers", issuers[:10])
    for n in names[:200]:
        if n != domain:
            rep.rel(domain, "subdomain", n, "crt.sh")


def src_greynoise(rep: Report, ip: str, key: str | None) -> None:
    d = get_json(f"https://api.greynoise.io/v3/community/{ip}", {"key": key} if key else None)
    if not d:
        rep.f("GreyNoise", "result", "address not observed")
        return
    rep.sections["greynoise"] = d
    rep.f("GreyNoise", "scans the Internet (noise)", d.get("noise"))
    rep.f("GreyNoise", "known service (RIOT)", d.get("riot"))
    rep.f("GreyNoise", "classification", d.get("classification"))
    rep.f("GreyNoise", "name", d.get("name"))


def src_abuseipdb(rep: Report, ip: str, key: str) -> None:
    d = (get_json(f"https://api.abuseipdb.com/api/v2/check?ipAddress={ip}&maxAgeInDays=365", {"Key": key}) or {}).get("data", {})
    rep.sections["abuseipdb"] = d
    rep.f("AbuseIPDB", "abuse confidence", f"{d.get('abuseConfidenceScore')}% ({d.get('totalReports')} reports)")
    rep.f("AbuseIPDB", "usage type", d.get("usageType"))
    rep.f("AbuseIPDB", "last reported", d.get("lastReportedAt"))


def src_virustotal(rep: Report, kind: str, value: str, key: str) -> None:
    path = {"domain": "domains", "ipv4": "ip_addresses", "ipv6": "ip_addresses"}[kind]
    d = (get_json(f"https://www.virustotal.com/api/v3/{path}/{value}", {"x-apikey": key}) or {}).get("data", {}).get("attributes", {})
    st = d.get("last_analysis_stats", {})
    rep.sections["virustotal"] = {"stats": st, "reputation": d.get("reputation")}
    rep.f("VirusTotal", "engines: malicious / suspicious", f"{st.get('malicious', 0)} / {st.get('suspicious', 0)} (of {sum(st.values()) if st else 0})")
    rep.f("VirusTotal", "reputation", d.get("reputation"))


# ------------------------------------------------------------------ orchestration
def run(raw: str) -> dict:
    kind, value = classify(raw)
    rep = Report(value, kind)
    host = value.split("@", 1)[1] if kind == "email" else value
    jobs: list[tuple[str, object, tuple]] = []

    def add(name, fn, *a):
        jobs.append((name, fn, a))

    if kind in ("domain", "email"):
        add("dns", src_dns, rep, host)
        add("rdap", src_rdap, rep, "domain", host)
        if kind == "domain":
            add("crtsh", src_crtsh, rep, host)
    if kind in ("ipv4", "ipv6"):
        add("ptr", src_ptr, rep, value)
        add("rdap", src_rdap, rep, kind, value)
        add("ripestat", src_ripe, rep, value, kind)
        add("internetdb", src_internetdb, rep, value)
        add("ipwho", src_ipwho, rep, value)
        add("tor", src_tor, rep, value)
        add("cloudflare", src_cloudflare, rep, [value])
        add("greynoise", src_greynoise, rep, value, os.environ.get("GREYNOISE_KEY"))
        if os.environ.get("ABUSEIPDB_KEY"):
            add("abuseipdb", src_abuseipdb, rep, value, os.environ["ABUSEIPDB_KEY"])
    if kind == "asn":
        add("rdap", src_rdap, rep, "asn", value)
        add("ripestat", src_ripe, rep, value, "asn")
    if os.environ.get("VT_KEY") and kind in ("domain", "ipv4", "ipv6"):
        add("virustotal", src_virustotal, rep, kind, value, os.environ["VT_KEY"])

    def timed(name, fn, a):
        t0 = time.monotonic()
        try:
            fn(*a)
        except Exception as e:
            rep.errors[name] = f"{type(e).__name__}: {e}"
            rep.f(name, "source error", f"{type(e).__name__}: {e}")
        rep.timing[name] = round(time.monotonic() - t0, 2)

    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(lambda j: timed(*j), jobs))

    # second wave: for a domain — analyse the IP addresses it points to (Cloudflare, network)
    if kind in ("domain", "email"):
        ips = [x for t in ("A", "AAAA") for x in (rep.sections.get("dns", {}).get(t) or []) if isinstance(x, str)]
        if ips:
            timed("cloudflare", src_cloudflare, (rep, ips))
            seen = set()
            for ip in ips:
                net = str(ipaddress.ip_network(ip + ("/24" if ":" not in ip else "/48"), strict=False))
                if net in seen or len(seen) >= 3:
                    continue
                seen.add(net)
                timed(f"ripestat:{ip}", src_ripe, (rep, ip, "ipv6" if ":" in ip else "ipv4", f" ({ip})"))

    order = ["DNS (DoH)", "RDAP", "RIPEstat", "RIPEstat (GeoLite)", "ipwho.is", "Shodan InternetDB", "Cloudflare ranges",
             "Tor Onionoo", "crt.sh", "GreyNoise", "AbuseIPDB", "VirusTotal"]
    rep.findings.sort(key=lambda x: order.index(x["source"]) if x["source"] in order else len(order))
    return {"target": rep.trop, "type": kind, "sources": len(rep.timing), "errors": len(rep.errors),
            "findings": rep.findings, "relations": rep.relations, "sections": rep.sections,
            "timing": rep.timing, "source_errors": rep.errors}


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from .net import install_socks_from_env
    install_socks_from_env()
    print(json.dumps(run(sys.argv[1]), ensure_ascii=False, indent=2))
