"""Group "Media and verification": FileLab (file metadata), LensLab (reverse image search), FactLab."""
from __future__ import annotations

import hashlib
import re
import struct
import zipfile
from datetime import datetime, timezone

from .kit import input_file, q

MAGIC = [(b"\xff\xd8\xff", "JPEG"), (b"\x89PNG\r\n\x1a\n", "PNG"), (b"GIF8", "GIF"), (b"%PDF", "PDF"), (b"PK\x03\x04", "ZIP / Office / EPUB"),
         (b"RIFF", "RIFF (WEBP/WAV/AVI)"), (b"\x1aE\xdf\xa3", "Matroska / WebM"), (b"ID3", "MP3"), (b"OggS", "OGG"), (b"fLaC", "FLAC"),
         (b"7z\xbc\xaf\x27\x1c", "7-Zip"), (b"Rar!", "RAR"), (b"\x1f\x8b", "GZIP"), (b"MZ", "Windows executable (PE)"),
         (b"\x7fELF", "ELF (Linux)"), (b"\xd0\xcf\x11\xe0", "Office 97-2003 (OLE)"), (b"II*\x00", "TIFF / RAW"), (b"MM\x00*", "TIFF / RAW"),
         (b"BM", "BMP"), (b"SQLite format 3", "SQLite")]

TAGS = {0x010F: "camera make", 0x0110: "camera model", 0x0131: "software", 0x0132: "modified", 0x013B: "artist",
        0x8298: "copyright", 0x9003: "date taken", 0x9004: "date digitised", 0x9011: "time zone offset", 0xA431: "body serial number",
        0xA434: "lens", 0xA435: "lens serial number", 0x010E: "description", 0xA420: "unique image ID", 0x829A: "exposure time",
        0x829D: "f-number", 0x8827: "ISO", 0x920A: "focal length", 0xA002: "width", 0xA003: "height", 0x0112: "orientation"}
GPS = {1: "N/S", 2: "latitude", 3: "E/W", 4: "longitude", 6: "altitude", 7: "GPS time (UTC)", 29: "GPS date", 17: "image direction"}


def _exif(tiff: bytes) -> dict:
    out = {}
    end = "<" if tiff[:2] == b"II" else ">"
    def u16(o): return struct.unpack(end + "H", tiff[o:o + 2])[0]
    def u32(o): return struct.unpack(end + "I", tiff[o:o + 4])[0]
    def val(t, n, o):
        size = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8}.get(t, 1)
        p = o if size * n <= 4 else u32(o)
        if t == 2: return tiff[p:p + n].rstrip(b"\0").decode("utf-8", "replace").strip()
        if t == 3: return [u16(p + 2 * i) for i in range(n)] if n > 1 else u16(p)
        if t in (4, 9): return u32(p)
        if t in (5, 10):
            r = []
            for i in range(n):
                a, b = struct.unpack(end + ("ii" if t == 10 else "II"), tiff[p + 8 * i:p + 8 * i + 8])
                r.append(a / b if b else 0)
            return r if n > 1 else r[0]
        if t == 7: return tiff[p:p + min(n, 64)]
        return tiff[p]
    def ifd(o, names, prefix=""):
        sub = {}
        if o + 2 > len(tiff): return sub
        for i in range(u16(o)):
            e = o + 2 + 12 * i
            if e + 12 > len(tiff): break
            tag, t, n = u16(e), u16(e + 2), u32(e + 4)
            try:
                v = val(t, n, e + 8)
            except Exception:
                continue
            if tag in (0x8769, 0x8825):
                sub[tag] = v
            elif tag in names:
                out[prefix + names[tag]] = v
        return sub
    try:
        sub = ifd(u32(4), TAGS)
        if 0x8769 in sub: ifd(sub[0x8769], TAGS)
        if 0x8825 in sub: ifd(sub[0x8825], GPS, "GPS ")
    except Exception:
        pass
    return out


def _dms(v, ref):
    if not isinstance(v, list) or len(v) != 3: return None
    d = v[0] + v[1] / 60 + v[2] / 3600
    return -d if ref in ("S", "W") else d


def _jpeg(data: bytes, rows: list, summ: dict):
    i = 2
    while i < len(data) - 4 and data[i] == 0xFF:
        m = data[i + 1]; ln = struct.unpack(">H", data[i + 2:i + 4])[0]; seg = data[i + 4:i + 2 + ln]
        if m == 0xE1 and seg[:6] == b"Exif\0\0":
            ex = _exif(seg[6:])
            lat = _dms(ex.pop("GPS latitude", None), ex.get("GPS N/S")); lon = _dms(ex.pop("GPS longitude", None), ex.get("GPS E/W"))
            if lat is not None and lon is not None:
                summ["GPS"] = f"{lat:.6f}, {lon:.6f}"
                rows.append({"group": "GPS", "field": "location", "value": f"{lat:.6f}, {lon:.6f} — https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}"})
            for k, v in ex.items():
                if isinstance(v, bytes): v = v.hex()
                if isinstance(v, float): v = round(v, 4)
                rows.append({"group": "EXIF", "field": k, "value": str(v)})
        elif m == 0xE1 and seg.startswith(b"http://ns.adobe.com/xap"):
            _xmp(seg.decode("utf-8", "replace"), rows)
        elif m == 0xEB and b"c2pa" in seg[:64]:
            summ["C2PA"] = "present (content provenance credential)"
        elif m == 0xFE:
            rows.append({"group": "JPEG", "field": "comment", "value": seg.decode("utf-8", "replace")[:300]})
        elif m == 0xDA:
            break
        i += 2 + ln


def _xmp(x: str, rows: list):
    for k in ("CreatorTool", "creator", "CreateDate", "ModifyDate", "MetadataDate", "DocumentID", "OriginalDocumentID", "History", "Credit",
              "DigitalSourceType", "softwareAgent"):
        for m in re.finditer(rf"{k}[=>\"\s]+[\"']?([^<\"']{{2,200}})", x):
            rows.append({"group": "XMP", "field": k, "value": m.group(1).strip()})
            break
    if "trainedAlgorithmicMedia" in x or "compositeWithTrainedAlgorithmicMedia" in x:
        rows.append({"group": "XMP", "field": "WARNING", "value": "AI-generated content marker (IPTC DigitalSourceType)"})


def filelab(file: str) -> dict:
    p = input_file(file)
    data = p.read_bytes()
    kind = next((n for m, n in MAGIC if data.startswith(m)), "unknown")
    if kind == "unknown" and b"<svg" in data[:2048]: kind = "SVG (vector graphics, XML text)"
    if data[4:8] == b"ftyp": kind = f"ISO BMFF ({data[8:12].decode('latin1')}) — MP4/MOV/HEIC"
    st = p.stat()
    summ = {"file": p.name, "size [B]": len(data), "type (signature)": kind, "MD5": hashlib.md5(data).hexdigest(),
            "SHA-1": hashlib.sha1(data).hexdigest(), "SHA-256": hashlib.sha256(data).hexdigest()}
    rows = [{"group": "file system", "field": "modified", "value": datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat()},
            {"group": "file system", "field": "extension matches type", "value": "no — check!" if (p.suffix.lower() in (".jpg", ".jpeg") and kind != "JPEG") or (p.suffix.lower() == ".png" and kind != "PNG") or (p.suffix.lower() == ".pdf" and kind != "PDF") else "yes / n/a"}]
    if kind == "JPEG":
        _jpeg(data, rows, summ)
    elif kind == "PNG":
        i = 8
        while i < len(data) - 12:
            ln = struct.unpack(">I", data[i:i + 4])[0]; t = data[i + 4:i + 8]; c = data[i + 8:i + 8 + ln]
            if t == b"IHDR": summ["dimensions"] = "%dx%d" % struct.unpack(">II", c[:8])
            elif t in (b"tEXt", b"iTXt"):
                k, _, v = c.partition(b"\0")
                txt = v.decode("utf-8", "replace").strip("\0")
                if k == b"XML:com.adobe.xmp": _xmp(txt, rows)
                else: rows.append({"group": "PNG text", "field": k.decode("latin1"), "value": txt[:500]})
            elif t == b"eXIf": [rows.append({"group": "EXIF", "field": k, "value": str(v)}) for k, v in _exif(c).items()]
            elif t == b"caBX": summ["C2PA"] = "present (content provenance credential)"
            elif t == b"IEND": break
            i += 12 + ln
        if b"parameters" in data[:200000] and b"Steps:" in data[:200000]:
            rows.append({"group": "PNG text", "field": "WARNING", "value": "Stable Diffusion generator parameters"})
    elif kind == "PDF":
        head = data[:2_000_000].decode("latin1")
        summ["PDF version"] = head[5:8]
        for k in ("Title", "Author", "Creator", "Producer", "CreationDate", "ModDate", "Subject", "Keywords"):
            m = re.search(rf"/{k}\s*\((.*?)\)(?=\s*/|\s*>>)", head, re.S)
            if m: rows.append({"group": "PDF Info", "field": k, "value": m.group(1)[:300]})
        _xmp(head, rows)
        summ["revisions (%%EOF)"] = head.count("%%EOF") + data[2_000_000:].count(b"%%EOF")
        if "/JavaScript" in head or "/JS" in head: rows.append({"group": "PDF", "field": "WARNING", "value": "contains JavaScript"})
    elif kind.startswith("ZIP"):
        try:
            with zipfile.ZipFile(p) as z:
                names = z.namelist()
                for core in ("docProps/core.xml", "docProps/app.xml", "meta.xml"):
                    if core in names:
                        x = z.read(core).decode("utf-8", "replace")
                        for m in re.finditer(r"<(?:\w+:)?(creator|lastModifiedBy|created|modified|Application|Company|revision|TotalTime|initial-creator|creation-date|generator)[^>]*>([^<]+)<", x):
                            rows.append({"group": "Office", "field": m.group(1), "value": m.group(2)})
                rows.append({"group": "archive", "field": "files", "value": f"{len(names)}: " + ", ".join(names[:15])})
        except zipfile.BadZipFile:
            pass
    strings = re.findall(rb"[\x20-\x7e]{6,}", data[:3_000_000])
    for rx, lab in ((rb"https?://[\w./?=&%-]{6,}", "URL in content"), (rb"[\w.+-]+@[\w-]+\.[\w.]{2,}", "e-mail in content"),
                    (rb"[A-Z]:\\\\?[\w\\ .-]{4,}", "Windows path")):
        found = sorted({m.group(0).decode() for s in strings for m in re.finditer(rx, s)})[:10]
        for f in found:
            rows.append({"group": "strings", "field": lab, "value": f[:200]})
    rows.append({"group": "verification", "field": "VirusTotal (by SHA-256)", "value": f"https://www.virustotal.com/gui/file/{summ['SHA-256']}"})
    if kind in ("JPEG", "PNG"):
        rows.append({"group": "verification", "field": "Content Credentials (C2PA)", "value": "https://contentcredentials.org/verify"})
        rows.append({"group": "verification", "field": "FotoForensics (ELA)", "value": "https://fotoforensics.com/"})
    return {**summ, "results": rows}


def lenslab(url: str) -> dict:
    u = q(url)
    rows = [{"engine": n, "link": l} for n, l in (
        ("Google Lens", f"https://lens.google.com/uploadbyurl?url={u}"), ("Yandex Images", f"https://yandex.com/images/search?rpt=imageview&url={u}"),
        ("Bing Visual Search", f"https://www.bing.com/images/search?view=detailv2&iss=sbi&q=imgurl:{u}"), ("TinEye", f"https://tineye.com/search?url={u}"),
        ("Baidu", f"https://graph.baidu.com/details?isfromtusoupc=1&tn=pc&carousel=0&image={u}"), ("Sogou", f"https://pic.sogou.com/ris?query={u}"),
        ("Karma Decay (Reddit)", f"http://karmadecay.com/search?q={u}"), ("SauceNAO", f"https://saucenao.com/search.php?url={u}"),
        ("FotoForensics", f"https://fotoforensics.com/?url={u}"), ("InVID / WeVerify (plugin)", "https://weverify.eu/verification-plugin/"),
        ("Forensically", "https://29a.ch/photo-forensics/"))]
    return {"image": url, "results": rows}


def factlab(query: str) -> dict:
    f = q(query)
    rows = [{"service": n, "link": l} for n, l in (
        ("Google Fact Check Explorer", f"https://toolbox.google.com/factcheck/explorer/search/{f};hl=en"), ("Demagog", f"https://demagog.org.pl/?s={f}"),
        ("AFP Sprawdzam", f"https://sprawdzam.afp.com/list?keys={f}"), ("Konkret24", f"https://konkret24.tvn24.pl/szukaj?q={f}"),
        ("FakeHunter (PAP)", f"https://fakehunter.pap.pl/"), ("EUvsDisinfo", f"https://euvsdisinfo.eu/disinformation-cases/?text={f}"),
        ("Snopes", f"https://www.snopes.com/search/?q={f}"), ("Full Fact", f"https://fullfact.org/search/?q={f}"),
        ("Polityfact", f"https://www.politifact.com/search/?q={f}"), ("EDMO", f"https://edmo.eu/?s={f}"),
        ("Wikipedia", f"https://pl.wikipedia.org/w/index.php?search={f}"), ("GDELT (articles)", f"https://api.gdeltproject.org/api/v2/doc/doc?query={f}&mode=artlist&format=html"))]
    flagged = re.findall(r"[\w.-]+\.(?:ru|su|by)\b|rt\.com|sputnik\w*\.\w+", query)
    summ = {"query": query}
    if flagged:
        summ["WARNING"] = "the query contains a domain associated with EU-sanctioned / Russian state media: " + ", ".join(sorted(set(flagged)))
    return {**summ, "results": rows}
