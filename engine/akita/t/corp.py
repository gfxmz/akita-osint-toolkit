"""Group "Companies, registries and finance": RegistryPL, CorpScope, ChainLab."""
from __future__ import annotations

import hashlib
import os
import re
from datetime import date

from .kit import get_json, q


# ================================================================== RegistryPL
def registrypl(nip: str = "", regon: str = "", krs: str = "") -> dict:
    nip, regon, krs = (re.sub(r"\D", "", x) for x in (nip, regon, krs))
    if not (nip or regon or krs):
        raise ValueError("Provide NIP, REGON or KRS")
    rows, rel, summary = [], [], {}
    today = date.today().isoformat()
    if nip or regon:
        kind, val = ("nip", nip) if nip else ("regon", regon)
        try:
            d = get_json(f"https://wykazpodatnikowvat.mf.gov.pl/api/search/{kind}/{val}?date={today}", timeout=30)
            s = ((d or {}).get("result") or {}).get("subject")
            if s:
                summary.update({"name": s.get("name"), "VAT status": s.get("statusVat"), "NIP": s.get("nip"),
                                "REGON": s.get("regon"), "KRS": s.get("krs") or ""})
                krs = krs or (s.get("krs") or "")
                for k, lab in (("workingAddress", "business address"), ("residenceAddress", "registered address / seat"),
                               ("registrationLegalDate", "registration date"), ("registrationDenialDate", "VAT registration refused"),
                               ("removalDate", "removed from VAT"), ("restorationDate", "VAT restored")):
                    if s.get(k):
                        rows.append({"source": "MF VAT white list", "field": lab, "value": s[k]})
                accs = s.get("accountNumbers") or []
                summary["accounts on the white list"] = len(accs)
                for i, acc in enumerate(accs):
                    rows.append({"source": "MF VAT white list", "field": "bank account", "value": acc})
                    if i < 15:  # graph: first accounts only, full list in the table
                        rel.append({"from": s.get("name"), "relation": "account", "to": acc, "source": "MF VAT white list"})
                for grp, lab in (("representatives", "representative"), ("authorizedClerks", "commercial proxy"), ("partners", "shareholder")):
                    for p in s.get(grp) or []:
                        who = " ".join(x for x in (p.get("firstName"), p.get("lastName"), p.get("companyName")) if x)
                        rows.append({"source": "MF VAT white list", "field": lab, "value": who})
                        rel.append({"from": who, "relation": lab, "to": s.get("name"), "source": "MF VAT white list"})
            else:
                rows.append({"source": "MF VAT white list", "field": "result", "value": "entity not found in the VAT register"})
        except Exception as e:
            rows.append({"source": "MF VAT white list", "field": "error", "value": str(e)[:300]})
    if krs:
        krs = krs.zfill(10)
        for rej in ("P", "S"):
            try:
                d = get_json(f"https://api-krs.ms.gov.pl/api/krs/OdpisAktualny/{krs}?rejestr={rej}&format=json", timeout=30)
            except Exception:
                continue
            odpis = (d or {}).get("odpis") or {}
            dane = odpis.get("dane") or {}
            d1 = dane.get("dzial1") or {}
            dp = d1.get("danePodmiotu") or {}
            summary.setdefault("name", dp.get("name"))
            summary["legal form"] = dp.get("formaPrawna")
            summary["KRS"] = krs
            nag = odpis.get("naglowekA") or {}
            for lab, v in (("KRS registration date", nag.get("dataRejestracjiWKRS")), ("last entry", (nag.get("dataOstatniegoWpisu"))),
                           ("seat", ((d1.get("siedzibaIAdres") or {}).get("address"))),
                           ("share capital", ((d1.get("kapital") or {}).get("wysokoscKapitaluZakladowego")))):
                if v:
                    rows.append({"source": "KRS", "field": lab, "value": v if isinstance(v, str) else ", ".join(f"{k}: {x}" for k, x in v.items() if isinstance(x, str))})
            d2 = dane.get("dzial2") or {}
            for organ in (d2.get("reprezentacja") or {}).get("sklad") or []:
                who = " ".join(filter(None, [(organ.get("imiona") or {}).get("imie"), (organ.get("nazwisko") or {}).get("nazwiskoICzlon")]))
                rows.append({"source": "KRS", "field": f"board: {organ.get('funkcjaWOrganie', '')}", "value": who})
                rel.append({"from": who, "relation": organ.get("funkcjaWOrganie") or "board member", "to": summary.get("name"), "source": "KRS"})
            for w in (d1.get("wspolnicySpzoo") or []):
                who = " ".join(filter(None, [(w.get("imiona") or {}).get("imie"), (w.get("nazwisko") or {}).get("nazwiskoICzlon"), w.get("name")]))
                rows.append({"source": "KRS", "field": "shareholder", "value": f"{who} {w.get('posiadaneUdzialy', '')}".strip()})
                rel.append({"from": who, "relation": "shareholder", "to": summary.get("name"), "source": "KRS"})
            rows.append({"source": "KRS", "field": "extract", "value": f"https://wyszukiwarka-krs.ms.gov.pl/ (KRS {krs}, register {rej})"})
            break
        else:
            rows.append({"source": "KRS", "field": "result", "value": "no extract (entity does not exist or the API is unavailable)"})
    for lab, u in (("CEIDG", "https://aplikacja.ceidg.gov.pl/ceidg/ceidg.public.ui/search.aspx"),
                   ("Insolvent Debtors Register / KRZ", "https://krz.ms.gov.pl/"),
                   ("Court and Business Gazette (MSiG)", "https://ems.ms.gov.pl/"),
                   ("CRBR (beneficial owners)", "https://crbr.podatki.gov.pl/adcrbr/#/wyszukaj"),
                   ("rejestr.io", f"https://rejestr.io/szukaj?q={q(nip or krs or regon)}")):
        rows.append({"source": lab, "field": "link", "value": u})
    return {**{k: v for k, v in summary.items() if v}, "results": rows, "relations": rel}


# ================================================================== CorpScope
def corpscope(name: str = "", lei: str = "") -> dict:
    if not (name or lei):
        raise ValueError("Provide a name or LEI")
    rows, rel = [], []
    try:
        note = ""
        if lei:
            d = get_json(f"https://api.gleif.org/api/v1/lei-records/{q(lei)}", timeout=30)
            recs = [d.get("data")] if d and d.get("data") else []
        else:
            d = get_json(f"https://api.gleif.org/api/v1/lei-records?filter[entity.legalName]={q(name)}&page[size]=20", timeout=30)
            recs = (d or {}).get("data") or []
            note = ""
            if not recs:  # former and alternative names: full-text search, then the longest word
                for term_ in (name, max(re.findall(r"[\w-]{3,}", name) or [name], key=len)):
                    d = get_json(f"https://api.gleif.org/api/v1/lei-records?filter[fulltext]={q(term_)}&page[size]=20", timeout=30)
                    recs = (d or {}).get("data") or []
                    if recs:
                        note = f"full-text match: \"{term_}\""
                        break
            if not recs:
                d = get_json(f"https://api.gleif.org/api/v1/fuzzycompletions?field=entity.legalName&q={q(name)}", timeout=30)
                for f in (d or {}).get("data") or []:
                    rows.append({"source": "GLEIF (similar)", "name": f["attributes"]["value"], "LEI": ((f.get("relationships") or {}).get("lei-records") or {}).get("data", {}).get("id", ""), "country": "", "status": "", "address": ""})
        for r in recs:
            a = r["attributes"]; e = a["entity"]
            addr = e.get("legalAddress") or {}
            rows.append({"source": "GLEIF", "name": e["legalName"]["name"], "LEI": a["lei"], "country": e.get("jurisdiction"),
                         "status": e.get("status"), "address": ", ".join(filter(None, [*(addr.get("addressLines") or []), addr.get("postalCode"), addr.get("city"), addr.get("country")]))})
        if len(recs) == 1:
            L = recs[0]["attributes"]["lei"]; ename = recs[0]["attributes"]["entity"]["legalName"]["name"]
            for kind, lab in (("direct-parent", "direct parent"), ("ultimate-parent", "ultimate parent")):
                try:
                    p = get_json(f"https://api.gleif.org/api/v1/lei-records/{L}/{kind}", timeout=20)
                    if p and p.get("data"):
                        pn = p["data"]["attributes"]["entity"]["legalName"]["name"]
                        rows.append({"source": "GLEIF", "name": pn, "LEI": p["data"]["id"], "country": "", "status": lab, "address": ""})
                        rel.append({"from": pn, "relation": lab, "to": ename, "source": "GLEIF"})
                except Exception:
                    pass
    except Exception as e:
        rows.append({"source": "GLEIF", "name": "error", "LEI": "", "country": "", "status": "", "address": str(e)[:300]})
    key = os.environ.get("OPENSANCTIONS_API_KEY")
    term = name or lei
    if key:
        try:
            d = get_json(f"https://api.opensanctions.org/search/default?q={q(term)}&limit=10", headers={"Authorization": f"ApiKey {key}"}, timeout=30)
            for r in (d or {}).get("results") or []:
                rows.append({"source": "OpenSanctions", "name": r.get("caption"), "LEI": r.get("id"), "country": ", ".join((r.get("properties") or {}).get("country") or []),
                             "status": ", ".join(r.get("datasets") or [])[:200], "address": r.get("schema")})
        except Exception as e:
            rows.append({"source": "OpenSanctions", "name": "error", "LEI": "", "country": "", "status": "", "address": str(e)[:200]})
    for lab, u in (("OpenSanctions", f"https://www.opensanctions.org/search/?q={q(term)}"), ("OpenCorporates", f"https://opencorporates.com/companies?q={q(term)}"),
                   ("ICIJ Offshore Leaks", f"https://offshoreleaks.icij.org/search?q={q(term)}"), ("UK Companies House", f"https://find-and-update.company-information.service.gov.uk/search?q={q(term)}"),
                   ("Polish MSWiA sanctions list", "https://www.gov.pl/web/mswia/lista-osob-i-podmiotow-objetych-sankcjami"), ("EU Sanctions Map", "https://www.sanctionsmap.eu/")):
        rows.append({"source": lab, "name": "link", "LEI": "", "country": "", "status": "", "address": u})
    return {"query": term, **({"note": note} if not lei and note else {}), "GLEIF records": sum(1 for r in rows if r["source"] == "GLEIF" and r["LEI"]), "results": rows, "relations": rel}


# ================================================================== ChainLab
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def _b58check(a: str) -> bool:
    n = 0
    for c in a:
        if c not in B58:
            return False
        n = n * 58 + B58.index(c)
    raw = n.to_bytes(25, "big") if n.bit_length() <= 200 else b""
    return len(raw) == 25 and hashlib.sha256(hashlib.sha256(raw[:-4]).digest()).digest()[:4] == raw[-4:]


def _bech32(a: str) -> bool:
    CH = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
    a = a.lower()
    hrp, _, data = a.rpartition("1")
    if not hrp or any(c not in CH for c in data) or len(data) < 6:
        return False
    vals = [CH.index(c) for c in data]
    gen = [0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3]
    chk = 1
    for v in [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp] + vals:
        b = chk >> 25
        chk = (chk & 0x1ffffff) << 5 ^ v
        for i in range(5):
            chk ^= gen[i] if (b >> i) & 1 else 0
    return chk in (1, 0x2bc830a3)


def chainlab(address: str) -> dict:
    a = address.strip()
    rows, rel, summary = [], [], {"address": a}
    if re.fullmatch(r"0x[0-9a-fA-F]{40}", a):
        summary["network"] = "Ethereum (EVM)"
        try:
            d = get_json(f"https://eth.blockscout.com/api/v2/addresses/{a}", timeout=30)
            summary["ETH balance"] = int(d.get("coin_balance") or 0) / 1e18
            summary["contract"] = "yes" if d.get("is_contract") else "no"
            if d.get("name"):
                summary["label"] = d["name"]
            t = get_json(f"https://eth.blockscout.com/api/v2/addresses/{a}/transactions", timeout=30)
            for tx in ((t or {}).get("items") or [])[:50]:
                f = (tx.get("from") or {}).get("hash"); to = (tx.get("to") or {}).get("hash")
                rows.append({"time": tx.get("timestamp"), "transaction": tx.get("hash"), "from": f, "to": to, "amount": int(tx.get("value") or 0) / 1e18, "unit": "ETH"})
                if f and to:
                    rel.append({"from": f, "relation": "ETH transfer", "to": to, "source": "Blockscout"})
        except Exception as e:
            rows.append({"time": "", "transaction": "error", "from": "", "to": "", "amount": "", "unit": str(e)[:200]})
        links = [("Etherscan", f"https://etherscan.io/address/{a}"), ("Blockscout", f"https://eth.blockscout.com/address/{a}")]
    elif (a.lower().startswith(("bc1", "tb1")) and _bech32(a)) or (a[:1] in "123mn" and _b58check(a)):
        summary["network"] = "Bitcoin"
        summary["format"] = "bech32" if a.lower().startswith("bc1") else ("P2SH" if a[0] == "3" else "P2PKH")
        try:
            d = get_json(f"https://blockstream.info/api/address/{a}", timeout=30)
            cs = d["chain_stats"]
            summary["BTC balance"] = (cs["funded_txo_sum"] - cs["spent_txo_sum"]) / 1e8
            summary["BTC received"] = cs["funded_txo_sum"] / 1e8
            summary["transactions"] = cs["tx_count"]
            txs = get_json(f"https://blockstream.info/api/address/{a}/txs", timeout=30) or []
            for tx in txs[:25]:
                ins = {v.get("prevout", {}).get("scriptpubkey_address") for v in tx.get("vin", [])} - {None}
                outs = [(o.get("scriptpubkey_address"), o.get("value", 0)) for o in tx.get("vout", [])]
                t = (tx.get("status") or {}).get("block_time")
                from datetime import datetime, timezone
                when = datetime.fromtimestamp(t, timezone.utc).isoformat() if t else "unconfirmed"
                net = sum(v for o, v in outs if o == a) - sum(v.get("prevout", {}).get("value", 0) for v in tx.get("vin", []) if v.get("prevout", {}).get("scriptpubkey_address") == a)
                rows.append({"time": when, "transaction": tx["txid"], "from": ", ".join(sorted(ins))[:200], "to": ", ".join(o for o, _ in outs if o)[:200], "amount": net / 1e8, "unit": "BTC (address net)"})
                for i in ins:
                    for o, _ in outs:
                        if o and o != i and (i == a or o == a):
                            rel.append({"from": i, "relation": "BTC transfer", "to": o, "source": "Blockstream"})
        except Exception as e:
            rows.append({"time": "", "transaction": "error", "from": "", "to": "", "amount": "", "unit": str(e)[:200]})
        links = [("Blockstream", f"https://blockstream.info/address/{a}"), ("mempool.space", f"https://mempool.space/address/{a}"),
                 ("WalletExplorer", f"https://www.walletexplorer.com/address/{a}")]
    else:
        raise ValueError("Unrecognised or invalid address (supported: Bitcoin, Ethereum/EVM)")
    for lab, u in links + [("OFAC SDN (crypto addresses)", "https://sanctionssearch.ofac.treas.gov/"), ("Chainabuse", f"https://www.chainabuse.com/address/{a}")]:
        rows.append({"time": "", "transaction": "link", "from": lab, "to": u, "amount": "", "unit": ""})
    seen = set(); rel = [r for r in rel if not ((r["from"], r["to"]) in seen or seen.add((r["from"], r["to"])))][:200]
    return {**summary, "results": rows, "relations": rel}
