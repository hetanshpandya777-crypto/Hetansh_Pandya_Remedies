"""Build data.enc.json for the Remedies In-Depth site from the knowledge base.

Reads   C:\\Users\\hetan\\Downloads\\SA\\Remedies In-Depth\\_KNOWLEDGE_BASE  (class notes, PDF notes, master parts,
        ASR + translations, REMEDY_REFERENCE.xlsx) and the data modules in C:\\Users\\hetan\\remedies-kb-tools\\scripts.
Writes  ../data.enc.json   (gzip → AES-256-GCM, key = PBKDF2-SHA256(passphrase, salt, 310 000))
Needs   the tools venv (markdown, cryptography, openpyxl) and the passphrase in ../private/passphrase.txt (git-ignored).
Run     C:\\Users\\hetan\\remedies-kb-tools\\venv\\Scripts\\python.exe build\\build_site.py
Nothing from the course is committed in plain text."""
import os, re, sys, json, gzip, base64, secrets, unicodedata, datetime
import markdown, openpyxl
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
KB = r"C:\Users\hetan\Downloads\SA\Remedies In-Depth\_KNOWLEDGE_BASE"
W = os.path.join(KB, "_work"); M = os.path.join(W, "master")
TOOLS = r"C:\Users\hetan\remedies-kb-tools\scripts"
sys.path.insert(0, TOOLS)
from topics_data import TOPICS
from remedy_data import MATRIX, PLANETS, TITHI, NAKSHATRA, YOGA, KARANA, VARA, VRATAS, RULES
sys.path.insert(0, HERE)
import vrata_guides, mantra_guide, entities
RAW = {}  # section id → its markdown, for the index

CLASSES = [("C1", "C01", "Introduction & Pañcāṅga Remedies", "2023-04-23"), ("C2", "C02", "Finding Planets who Need Remedies", "2023-04-30"),
           ("C3", "C03", "Q&A, Rings, Gemstones", "2023-05-07"), ("C4", "C04", "Alchemy of Mantras", "2023-05-14"),
           ("C5", "C05", "Herbs of Planets, Foods, Vrata", "2023-05-21"), ("C5.1", "C05.1", "The Bādhā, Part 1", "2023-05-28"),
           ("C5.2", "C05.2", "The Bādhā, Part 2", "2023-05-29"), ("C6", "C06", "Health, Wealth, Intelligence", "2023-06-04"),
           ("C7", "C07", "Pañcāṅga Remedies (Simplified)", "2023-06-11"), ("C8", "C08", "Tithi Remedies (Food Based)", "2023-06-18"),
           ("C9", "C09", "Ekādaśī (Part 2), Cāturmāsya", "2023-06-25"), ("C10.1", "C10.1", "Pilgrimage (Part 1)", "2023-07-02"),
           ("C11", "C11", "Temple Visiting as Remedy", "2023-07-16")]
PDFS = [("P-GRAHA", "Graha Remedies", 30, "Apr 2022"), ("P-MANTRA", "Graha Mantras (10 types)", 174, "Apr 2023"),
        ("P-STOTRA", "Graha Stotras", 64, "Apr 2023"), ("P-PARASHARA", "Remedies of Parāśara", 57, "Aug 2022"),
        ("P-VRATA", "Vrata & Penance", 153, "May 2023"), ("P-TEMPLE", "Temple Visiting as Remedy", 212, "Jun 2023")]
ORDER = [c[0] for c in CLASSES] + [p[0] for p in PDFS]
tos = lambda x: sum(int(v) * m for v, m in zip(x.split(":"), (3600, 60, 1)))
slug = lambda s: re.sub(r"[^A-Za-z0-9.]+", "-", s)

# ---------------------------------------------------------------- markdown → html with live citations
MD = markdown.Markdown(extensions=["tables", "sane_lists"])
DEV = re.compile(r"[\u0900-\u097F][\u0900-\u097F\u200c\u200d\s।॥०-९ऽ.,:;'’\-–—()|]*[\u0900-\u097F।॥]")
TIME = r"\d\d:\d\d:\d\d"

def link_times(inner, cid):
    return re.sub(TIME, lambda m: f'<a class="ct" href="#/t/{cid}/{tos(m.group(0))}">{m.group(0)}</a>', inner)

def linkify(h, cur=None):
    # [C4 · 01:44:26], [C10.1 · 00:34:40–00:36:28, 01:18:34], [C4 · 01:44:26]; [C1]
    def cls(m):
        cid, rest = m.group(1), m.group(2)
        return f'[<a class="cs" href="#/src/{cid}">{cid}</a> · {link_times(rest, cid)}]'
    h = re.sub(r"\[(C\d+(?:\.\d)?) · ([^\]<]{4,120})\]", cls, h)
    h = re.sub(r"\[(C\d+(?:\.\d)?)\]", lambda m: f'[<a class="cs" href="#/src/{m.group(1)}">{m.group(1)}</a>]', h)
    h = re.sub(r"\[(C\d+(?:\.\d)?) notes\]", lambda m: f'[<a class="cs" href="#/src/{m.group(1)}">{m.group(1)} notes</a>]', h)
    if cur:  # bare [00:12:00] or [00:12:00–00:13:10] inside a class's own notes
        h = re.sub(r"\[(" + TIME + r"(?:[–-]" + TIME + r")?(?:, " + TIME + r")*)\]", lambda m: "[" + link_times(m.group(1), cur) + "]", h)
    def pdf(m):
        pid, kind, a = m.group(1), m.group(2), m.group(3)
        return f'<a class="cp" href="#/p/{pid}/{a}">{pid} {kind}{a}</a>'
    h = re.sub(r"(P-(?:GRAHA|MANTRA|STOTRA|PARASHARA|VRATA|TEMPLE))\s(p\.|pp\.)(\d+)", pdf, h)
    return h

def dev(h):
    out, pos = [], 0
    for m in re.finditer(r"<[^>]+>|[^<]+", h):
        t = m.group(0)
        out.append(t if t.startswith("<") else DEV.sub(lambda d: f'<span class="dv" lang="sa">{d.group(0)}</span>', t))
    return "".join(out)

def md(text, cur=None):
    MD.reset()
    return dev(linkify(MD.convert(text), cur))

# ---------------------------------------------------------------- class notes
sections, classes = {}, {}
for cid, fn, title, date in CLASSES:
    s = open(os.path.join(W, "classes", fn + "_notes.md"), encoding="utf-8").read()
    head, *rest = re.split(r"^(?=## \d\d:\d\d:\d\d)", s, flags=re.M)
    tail = ""
    if rest:
        m = re.search(r"^---\s*\n+(?=### )", rest[-1], re.M)
        if m: tail = rest[-1][m.start():]; rest[-1] = rest[-1][:m.start()]
    head = re.sub(r"^# .*\n", "", head).strip().rstrip("-").strip()
    ids = []
    for blk in rest:
        h = re.match(r"## (" + TIME + r")[–-](" + TIME + r")\s*[·—-]?\s*(.*)", blk)
        a, b, t = tos(h.group(1)), tos(h.group(2)), h.group(3).strip()
        body = blk.split("\n", 1)[1] if "\n" in blk else ""
        sid = f"{cid}@{a}"
        sections[sid] = {"src": cid, "a": a, "b": b, "t": t, "h": md(body.strip().rstrip("-").strip(), cid)}
        RAW[sid] = body.strip().rstrip("-").strip()
        ids.append(sid)
    classes[cid] = {"id": cid, "title": title, "date": date, "head": md(head, cid), "tail": md(tail.strip().lstrip("-").strip(), cid), "secs": ids}

# ---------------------------------------------------------------- PDF notes
pdfs = {}
for pid, title, n, date in PDFS:
    s = open(os.path.join(W, "pdf", pid, "notes.md"), encoding="utf-8").read()
    blocks = re.split(r"^(?=## )", s, flags=re.M)
    head = re.sub(r"^# .*\n", "", blocks[0]).strip()
    pages, extra = [], []
    for blk in blocks[1:]:
        h = blk.split("\n", 1); title_l = h[0][3:].strip(); body = h[1] if len(h) > 1 else ""
        m = re.match(r"p\.(\d+)\b\s*[—-]?\s*(.*)", title_l)
        if m:
            sid = f"{pid}#{int(m.group(1))}"
            if sid in sections:  # a second block for the same page: append
                sections[sid]["h"] += md(body.strip()); RAW[sid] += "\n\n" + body.strip(); continue
            sections[sid] = {"src": pid, "p": int(m.group(1)), "t": m.group(2).strip(" *\"") or "", "h": md(body.strip())}
            RAW[sid] = body.strip()
            pages.append(sid)
        else:
            extra.append({"t": title_l, "h": md(body.strip())})
    pdfs[pid] = {"id": pid, "title": title, "pages_n": n, "date": date, "head": md(head), "extra": extra, "pages": pages}

# ---------------------------------------------------------------- transcripts (ASR + translations)
transcripts = {}
for cid, *_ in CLASSES:
    tr = json.load(open(os.path.join(W, "translations", f"{cid}.json"), encoding="utf-8"))
    rows = []
    for line in open(os.path.join(W, "asr", f"{cid}.jsonl"), encoding="utf-8"):
        r = json.loads(line); fl = r.get("flags", [])
        if "silence" in fl: rows.append([r["start"], r["end"], "", "", "", 1]); continue
        txt = r["text"]; rep = "repetitive" in fl or "too_dense" in fl
        if rep:  # show the cleaner forced run instead of a loop
            alt = r.get("alt", {}); best = alt.get("hi" if r.get("lang") != "en" else "en", {}).get("text") or alt.get("en", {}).get("text") or txt
            txt = best
        rows.append([r["start"], r["end"], r.get("lang") or "", txt[:900], tr.get(str(r["i"]), ""), 1 if rep else 0])
    transcripts[cid] = rows

# ---------------------------------------------------------------- master parts (synthesis)
def master_parts():
    out = {}
    for f in sorted(os.listdir(M)):
        if not f.endswith(".md") or f.startswith(("07_", "13_", "15_", "90_")): continue
        s = open(os.path.join(M, f), encoding="utf-8").read()
        for blk in re.split(r"^(?=## )", s, flags=re.M):
            m = re.match(r"## (\d+\.\d+)\s+(.*)", blk)
            if m:
                out[m.group(1)] = {"n": m.group(1), "t": m.group(2).strip(), "h": md(blk.split("\n", 1)[1].strip() if "\n" in blk else "")}
    return out
msecs = master_parts()
def mfile(name):
    s = open(os.path.join(M, name), encoding="utf-8").read()
    return md(re.sub(r"^# .*\n", "", s, count=1))

# ---------------------------------------------------------------- topics, aligned across sources
SYN = {"T01": ["5.1"], "T02": ["5.2"], "T03": ["5.3"], "T04": ["6.2", "6.7"], "T05": ["6.1"], "T06": ["6.3"], "T07": ["6.4"],
       "T08": ["6.5"], "T09": ["6.5"], "T10": ["10.1"], "T11": ["10.2"], "T12": ["10.2"], "T13": ["9.6", "10.2"], "T14": ["10.2"],
       "T15": ["8.1"], "T16": ["8.2"], "T17": ["8.3"], "T18": ["8.4"], "T19": ["8.5"], "T20": ["8.4"], "T21": ["8.6"], "T22": ["8.6"],
       "T23": ["8.6"], "T24": ["8.6"], "T25": ["8.6"], "T26": ["8.7"], "T27": ["8.8"], "T28": ["8.9"], "T29": ["8.10"], "T30": ["8.10"],
       "T31": ["8.10"], "T35": ["6.4"], "T41": ["9.4"], "T42": ["9.3", "6.8"], "T43": ["9.1", "9.2", "9.5"], "T45": ["8.12"],
       "T47": ["11.1"], "T48": ["10.2"], "T49": ["8.12"], "T50": ["8.6", "8.13"], "T51": ["6.8", "8.13"], "T53": ["8.13"], "T05b": []}
REF = {"T32": ["tithi"], "T33": ["nakshatra"], "T34": ["yoga", "karana"], "T35": ["weekday"], "T45": ["temples"], "T46": ["matrix"],
       "T47": ["matrix"], "T52": ["mantras"], "T22": ["mantras"], "T09": ["matrix"], "T15": ["matrix"], "T16": ["matrix"], "T17": ["matrix"],
       "T18": ["matrix"], "T31": ["vratas"], "T29": ["vratas", "rules"], "T30": ["vratas"], "T36": ["vratas"], "T37": ["vratas"],
       "T38": ["vratas"], "T39": ["vratas"], "T40": ["vratas"], "T07": ["rules"]}
VKEY = {"T30": "Saṅkrānti", "T31": "Sunday|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|weekday", "T36": "Ekādaśī", "T37": "Cāturmāsya",
        "T38": "Caturthī|Saṅkaṣṭa", "T39": "Pradoṣa|Śiva", "T40": "Satyanārāyaṇa"}

def find_sec(src, loc):
    if src in classes:
        if re.match(TIME, loc or ""):
            t = tos(loc[:8])
            for sid in classes[src]["secs"]:
                if sections[sid]["a"] - 5 <= t <= sections[sid]["b"] + 5: return sid, t
        return None, None
    m = re.search(r"pp?\.(\d+)", loc or "")
    if m and src in pdfs:
        sid = f"{src}#{int(m.group(1))}"
        return (sid if sid in sections else None), int(m.group(1))
    return None, None

topics = []
for tid, name, cat, occ in TOPICS:
    oc = []
    for src, loc, role, adds in sorted(occ, key=lambda o: (ORDER.index(o[0]) if o[0] in ORDER else 99, o[1])):
        sid, at = find_sec(src, loc)
        oc.append({"s": src, "l": loc, "r": role, "a": dev(linkify(adds)), "sid": sid, "at": at})
    topics.append({"id": tid, "n": name, "c": cat, "syn": SYN.get(tid, []), "ref": REF.get(tid, []), "vk": VKEY.get(tid, ""), "o": oc})

# ---------------------------------------------------------------- reference tables
wb = openpyxl.load_workbook(os.path.join(KB, "REMEDY_REFERENCE.xlsx"), read_only=True)
mantras = [[r[0], r[1] or "", r[2] or "", r[3] or "", r[4] or "", r[5] or "", r[6] or ""] for r in list(wb["7.2 Mantra compendium"].iter_rows(values_only=True))[1:]]
temples = [[r[0], r[1], r[2], r[4]] for r in list(wb["7.5 Rasi to temple"].iter_rows(values_only=True))[1:] if r[1] and r[1] != "—"]
rule_row = [r for r in list(wb["7.5 Rasi to temple"].iter_rows(values_only=True))[1:] if str(r[0]).startswith("Usage")]
ref = {
    "planets": PLANETS,
    "matrix": [[a, {k: dev(linkify(str(v))) for k, v in d.items()}] for a, d in MATRIX],
    "mantras": [[c[0], c[1], dev(linkify(c[2][:220])), c[3], c[4], dev(linkify(c[5])), c[6]] for c in mantras],
    "tithi": [list(map(str, r)) for r in TITHI], "nakshatra": [list(map(str, r)) for r in NAKSHATRA],
    "yoga": [list(map(str, r)) for r in YOGA], "karana": [list(map(str, r)) for r in KARANA], "weekday": [list(map(str, r)) for r in VARA],
    "vratas": [[dev(linkify(str(x))) for x in r] for r in VRATAS], "rules": [[dev(linkify(str(x))) for x in r] for r in RULES],
    "temples": [[a, b, dev(c or ""), dev(linkify(d or ""))] for a, b, c, d in temples],
    "temple_rule": dev(linkify(f"{rule_row[0][2]} {rule_row[0][4]}")) if rule_row else "",
}
for row, c in zip(ref["mantras"], mantras):  # [7] = the mantra's kind, from its printed heading (C4 / P-MANTRA structure)
    row.append(mantra_guide.mtype(c[2]))

# ---------------------------------------------------------------- vrata guides (step by step, cited)
def inl(text):  # markdown for a table cell: no wrapping <p>
    h = md(text); return re.sub(r"^<p>(.*)</p>$", r"\1", h.strip(), flags=re.S)
guides = []
for g in vrata_guides.GUIDES:
    head = " ".join([g["name"], g["deity"], g["when"], g["gist"]])
    body = " ".join(t for _, _, t in g["secs"])
    guides.append({"id": g["id"], "n": g["name"], "g": g["group"], "d": g["deity"], "w": g["when"], "gist": inl(g["gist"]),
                   "secs": [{"k": k, "t": t, "h": md(x.strip())} for k, t, x in g["secs"]],
                   "tbl": g.get("table", ""), "e": entities.match_note(head), "e2": entities.match_note(body)})
ekadashi_rows = [[inl(x) for x in r] for r in vrata_guides.EKADASHI_LIST]

# ---------------------------------------------------------------- planet-wise mantra guidance
mg = {"types": [[k, l, md(w)] for k, l, _, w in mantra_guide.TYPES], "general": md(mantra_guide.GENERAL.strip()),
      "purpose": md(mantra_guide.PURPOSE.strip()), "planet": {p: md(t.strip()) for p, t in mantra_guide.PLANET.items()}}

# ---------------------------------------------------------------- the index: every bullet of every class and PDF page, tagged
def slide_units(lines):  # a PDF slide's text layer: title, then "•"-separated points → one item per point
    pts, cur = [], []
    for l in lines:
        t = l.lstrip(">").strip()
        if t in ("•", "o", "▪", "–") or re.match(r"^[•▪]\s", t):
            if cur: pts.append(" ".join(cur)); cur = []
            t = re.sub(r"^[•▪]\s*", "", t) if t not in ("•", "o", "▪", "–") else ""
        if t and t != "(no text layer)" and not t.startswith("[Devanagari line"): cur.append(t)
    if cur: pts.append(" ".join(cur))
    if not pts: return []
    title = pts[0] if len(pts) > 1 and len(pts[0]) < 70 else ""
    body = pts[1:] if title else pts
    return [(f"**{title}** — {p}" if title else p) for p in body if len(p) > 3]

def units(body):
    """Split a section's markdown into index items: top-level bullets (with their sub-lines), paragraphs,
    table rows (with the header names) and the points of a PDF slide's text layer."""
    out, cur, hdr = [], [], None
    def flush():
        if cur and "".join(cur).strip(): out.append(NL.join(cur).strip())
        cur.clear()
    lines = [l for l in body.split(NL) if not l.startswith("[LINK ")]
    i = 0
    while i < len(lines):
        line = lines[i]; i += 1
        if line.startswith("**Text layer"):
            flush(); tl = []
            while i < len(lines) and lines[i].startswith(">"): tl.append(lines[i]); i += 1
            out.extend(slide_units(tl)); continue
        if line.startswith("**Visual check"):  # keep only what was transcribed from the page image (Devanagari)
            flush(); vc = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith("**"): vc.append(lines[i]); i += 1
            if re.search(r"[ऀ-ॿ]", " ".join(vc)): out.append(NL.join(vc))
            continue
        if line.startswith("|"):
            flush(); cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c): continue
            if hdr is None: hdr = cells; continue
            out.append(" · ".join((f"**{h}:** {c}" if h and c else c) for h, c in zip(hdr + [""] * len(cells), cells) if c)); continue
        hdr = None
        if re.match(r"^#{1,6}\s", line) or line.strip() in ("---", "***") or not line.strip():
            flush(); continue
        if re.match(r"^(?:[-*+]|\d+\.)\s", line):
            flush()
        cur.append(line)
    flush()
    return out
NL = chr(10)
items, ents_it, ents_tr = [], {}, {}
EIDS = [e[1] for e in entities.E]
for sid in list(sections):
    s = sections[sid]; cur = s["src"] if s.get("a") is not None else None
    for u in units(RAW.get(sid, "")):
        hits = entities.match_note(u)
        if not hits: continue
        items.append([sid, md(u, cur)])
        for e in hits: ents_it.setdefault(e, []).append(len(items) - 1)
for cid, rows in transcripts.items():
    for k, r in enumerate(rows):
        txt = re.sub(r"<[^>]+>", " ", r[4] or "") or (r[3] if r[2] == "en" else "")
        for e in entities.match_tr(txt): ents_tr.setdefault(e, []).append([cid, k])
ents = [{"id": i, "k": k, "n": n, "alt": a, "it": ents_it.get(i, []), "tr": ents_tr.get(i, [])} for k, i, n, a, _, _ in entities.E]

# ---------------------------------------------------------------- pages from the master document
pages = {"map": mfile("04_course_map.md"), "issues": mfile("11_contradictions.md"), "gaps": mfile("12_gaps.md"),
         "glossary": mfile("14_glossary.md"), "complete": mfile("16_completeness.md"),
         "about": md(open(os.path.join(M, "01_03_front.md"), encoding="utf-8").read().split("[[TOC]]", 1)[1]),
         "audit": md(open(os.path.join(KB, "AUDIT_REPORT.md"), encoding="utf-8").read().split("\n", 1)[1])}

data = {"v": 1, "built": datetime.date.today().isoformat(), "classes": [classes[c[0]] for c in CLASSES], "pdfs": [pdfs[p[0]] for p in PDFS],
        "sections": sections, "transcripts": transcripts, "master": msecs, "topics": topics, "ref": ref, "pages": pages,
        "guides": guides, "gorder": vrata_guides.GROUP_ORDER, "ekadashi": ekadashi_rows, "mg": mg,
        "ents": ents, "kinds": entities.KINDS, "items": items}

raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
gz = gzip.compress(raw, 9)
pp_file = os.path.join(REPO, "private", "passphrase.txt")
pw = open(pp_file, encoding="utf-8").read().strip()
salt, iv, it = secrets.token_bytes(16), secrets.token_bytes(12), 310000
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=it).derive(pw.encode("utf-8"))
ct = AESGCM(key).encrypt(iv, gz, None)
b64 = lambda b: base64.b64encode(b).decode()
json.dump({"v": 1, "kdf": "PBKDF2-SHA256", "iter": it, "salt": b64(salt), "iv": b64(iv), "alg": "AES-256-GCM", "zip": "gzip", "built": data["built"], "data": b64(ct)},
          open(os.path.join(REPO, "data.enc.json"), "w"), separators=(",", ":"))
print(f"guides {len(guides)} · index items {len(items)} · entities {len(ents)} (transcript hits {sum(len(e['tr']) for e in ents)})")
print(f"sections {len(sections)} · topics {len(topics)} · mantras {len(mantras)} · raw {len(raw)/1e6:.1f} MB · gzip {len(gz)/1e6:.2f} MB · encrypted file written")
if "--plain" in sys.argv:  # local inspection only; private/ is git-ignored
    open(os.path.join(REPO, "private", "data.json"), "wb").write(raw)
