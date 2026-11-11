"""Gītā commentaries: one clean IAST witness record per BORI verse (schema commentary-witness-v2).

Query functions
---------------
verse_witnesses(locus: str) -> dict
    Input: a BORI verse locus "C.V" (1 <= C <= 18, 1 <= V <= chapter length).
    Output: the commentary-witness-v2 record of that verse (see RECORD below). It is read from the built
    store (internal/gita_pipeline/sources/commentary/C.V.json) when present, else built from the sources.
    Failure: ValueError for a malformed or out-of-range locus; FileNotFoundError when a required source file
    is absent (the commentaries are never silently dropped). A work that has nothing on the verse is listed
    under `no_comment` with its reason; a work whose source lacks the verse is listed with status "missing".

glosses_for_word(locus, form, stem=None, members=None, occurrence=0) -> list[dict]
    The word glosses of one verse word as another layer splits the verse (the grammar layer splits sandhi
    that the commentary record keeps as one token), aligned by the word and the gloss's pratīka, never by
    token index (see its docstring).

witnesses_for_word(locus, i, members=None, *, record=None, words=None, provenance=False) -> dict
verse_witnesses_selected(locus, *, record=None, words=None, provenance=False) -> dict
    The commentaries' material on grammar word i (or on every word of the verse), selected by code for the
    witness stage (M4) and the word studies only; nothing before the witness stage may read it. Per word:
    vigraha, construal (and derivation) sentences, disputes naming the other reading, short synonym glosses,
    each {text, works, kind, alignment}; identical text from several works is one item; one attribution line
    per work; no loci, paths, spans or schema (sources only with provenance=True). See their docstrings.

term_passages(term: str) -> dict
    Input: a Gītā term in IAST (a headword such as "prakṛti" or one of its listed forms).
    Output: {"term", "forms", "gita_verses", "defining_passages": [{work_id, locus, quote, kind, gita,
    verified}], "where_to_look"} from the doctrine survey's term index (copied into the store at build).
    Each quote is re-checked against its source line; `verified` records the outcome.
    Failure: KeyError when the term is not in the index; FileNotFoundError when the index is absent.

RECORD (commentary-witness-v2)
------------------------------
{"schema": "commentary-witness-v2", "verse": "7.2", "text": <BORI verse, IAST>,
 "tokens": [{"i", "pada"}],                       BORI padas; word_glosses refer to these indices
 "works": {work_id: {author, work, comments_on, tradition, label, status, copies: [{src, locus, script,
           role}]}},                               one entry per work; role is "primary" or "collated"
 "passages": [{work, covers, avatarana, text, members_at, variants, locus, copy, notes}],
 "word_glosses": [{token, tokens, pada, member, work, pratika, gloss, kind, against, locus, passage, span}],
 "chapter_context": [{work, locus, text}],         Yāmuna's verse for the chapter
 "no_comment": [{work, reason, locus}],
 "quoted_in": {file: [line, ...]}}                 second-order quotations of this verse

Invariants
- Every text is IAST, NFC, with `ṃ` (never `ṁ`), ASCII digits, avagraha `'`, and no hyphen: compound
  hyphens of the source are removed from `text` and their positions kept in `members_at`.
- One passage per (work, copy-text): a grouped comment is stored once with `covers` listing every verse it
  covers; the record of each covered verse carries it. No work appears twice: a second copy of the same work
  (gita/gita against the GRETIL file) is collated into `variants` of the primary copy.
- `avatarana` holds the commentator's introduction to the first covered verse (Śaṅkara's gita/gita
  introductions, which the source attaches to the end of the previous verse, are moved here).
- Citations are written `[cite …]`; manuscript sigla and editorial notes are moved into `variants`
  (kind "siglum"); Bengali-range daṇḍas are mapped; CSS, `=====` rules, page tags and placeholders are gone.
- A word gloss's `span` is a [start, end) character range in `passages[passage].text`; `pratika` is the
  commentary word that names the verse word, `gloss` the commentary text that explains it.
- A gloss is cut at the commentator's own markers (cut_gloss): before 'ity arthaḥ' / 'iti bhāvaḥ' and a
  standalone iti, at the daṇḍa, at a later '–', '=', '?' or ';' ('X – Y': Y glosses X); a bahuvrīhi vigraha
  is kept to its correlative ('mano yasya saḥ'); otherwise only the words in the pratīka's case and number
  (Vidyut kosha readings) with their dependents are kept ('udapāne kṣudrajalāśaye'). A gloss that is only a
  verb, particle, pronoun or conjunction ('bhavati', "'stu", 'eva', 'hi yasmāt') is dropped, and so is one
  whose pratīka is another case of the word (phalāt for phaleṣu) or a compound the word begins. Disputes,
  and statements about a word cited as a word ('tuśabdaḥ …'), are cut at the markers only. Measured by hand
  on 200 random glosses before and after (tests/fixtures/commentary_gloss_labels_200.json).
- `token` indexes the BORI padas, which split sandhi differently from the grammar layer (mayānagha is one
  token, two grammar words); join a gloss to another layer's word with glosses_for_word, never by index.
- `kind` is one of sense, vigraha, derivation, construal, dispute; `against` names the work (or "unnamed")
  a dispute argues against.
"""
from __future__ import annotations

import argparse
import bisect
import difflib
import functools
import json
import re
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]                     # vt-gita-fix
DEV = ROOT.parent
PRAKRIYA = DEV / "prakriya"
VT_DIR = DEV / "vedanta-timeline/data/sources/sanskrit/vedanta"
GG_FILE = PRAKRIYA / "sources/raw/upstream_data/secondaries/gita_gita/data/commentary.json"
OUT_DIR = ROOT / "internal/gita_pipeline/sources/commentary"
VIDYUT_SITE = PRAKRIYA / "tmp/vidyut-venv/lib/python3.12/site-packages"
VIDYUT_DATA = PRAKRIYA / "tmp/vidyut-data"
SCRATCH = Path("/private/tmp/claude-501/-Users-eeshan-Dev-prakriya/d17505e7-cee7-49c2-815a-5183c68df89d/"
               "scratchpad/survey/doctrine")

sys.path.insert(0, str(PRAKRIYA / "scripts/lookup"))
import lookup as L  # noqa: E402  (shared kit: BORI padas, gita/gita id map, chapter lengths)

SCHEMA = "commentary-witness-v2"
CHAPTER_LENGTHS = L.CHAPTER_LENGTHS
VT_FILES = {"sankara": "shankara_gita_bhasya.txt", "ramanuja": "ramanuja_gita_bhasya.txt",
            "madhva": "madhva_gita_bhasya.txt", "4comm": "gretil_bhg4comm_full.txt",
            "yamuna": "yamuna_gitarthasamgraha.txt"}

# ------------------------------------------------------------------------------------------- works
WORKS: dict[str, dict] = {
    "sankara.gbh": {"author": "Śaṅkara", "work": "Gītābhāṣya", "comments_on": None, "tradition": "Advaita",
                    "gg": 14, "vt": "sankara"},
    "anandagiri.tika": {"author": "Ānandagiri", "work": "ṭīkā on Śaṅkara's Gītābhāṣya", "comments_on": "sankara.gbh",
                        "tradition": "Advaita", "gg": 3},
    "dhanapati.bhd": {"author": "Dhanapati", "work": "Bhāṣyotkarṣadīpikā", "comments_on": "sankara.gbh",
                      "tradition": "Advaita", "gg": 4},
    "madhusudana.gud": {"author": "Madhusūdana Sarasvatī", "work": "Gūḍhārthadīpikā", "comments_on": None,
                        "tradition": "Advaita", "gg": 12, "c4": "madhusūdana"},
    "nilakantha": {"author": "Nīlakaṇṭha", "work": "commentary (gita/gita label 'Sri Neelkanth')", "comments_on": None,
                   "tradition": "Advaita", "gg": 6},
    "sridhara.sub": {"author": "Śrīdhara", "work": "Subodhinī", "comments_on": None, "tradition": "Advaita (Bhāgavata)",
                     "gg": 8, "c4": "śrīdhara"},
    "ramanuja.gbh": {"author": "Rāmānuja", "work": "Gītābhāṣya", "comments_on": None, "tradition": "Viśiṣṭādvaita",
                     "gg": 7, "vt": "ramanuja"},
    "desika.tc": {"author": "Vedānta Deśika", "work": "Tātparyacandrikā", "comments_on": "ramanuja.gbh",
                  "tradition": "Viśiṣṭādvaita", "gg": 9},
    "madhva.gbh": {"author": "Madhva", "work": "Gītābhāṣya", "comments_on": None, "tradition": "Dvaita",
                   "gg": 5, "vt": "madhva"},
    "jayatirtha.prd": {"author": "Jayatīrtha", "work": "Prameyadīpikā", "comments_on": "madhva.gbh",
                       "tradition": "Dvaita", "gg": 11},
    "abhinava.gas": {"author": "Abhinavagupta", "work": "Gītārthasaṃgraha", "comments_on": None,
                     "tradition": "Kashmir Śaiva", "gg": 10},
    "purusottama": {"author": "Puruṣottama", "work": "commentary (gita/gita label 'Sri Purushottamji')",
                    "comments_on": None, "tradition": "Vallabha (Puṣṭimārga)", "gg": 13},
    "vallabha": {"author": "Vallabha (gita/gita label)", "work": "commentary (gita/gita label 'Sri Vallabhacharya')",
                 "comments_on": None, "tradition": "Vallabha (Puṣṭimārga)", "gg": 15},
    "visvanatha.ssv": {"author": "Viśvanātha Cakravartin", "work": "Sārārthavarṣiṇī", "comments_on": None,
                       "tradition": "Gauḍīya", "c4": "viśvanātha"},
    "baladeva.gbh": {"author": "Baladeva Vidyābhūṣaṇa", "work": "Gītābhūṣaṇa", "comments_on": None,
                     "tradition": "Gauḍīya", "c4": "baladeva"},
    "yamuna.gas": {"author": "Yāmuna", "work": "Gītārthasaṃgraha", "comments_on": None,
                   "tradition": "Viśiṣṭādvaita", "level": "chapter"},
}
GG_WORK = {w["gg"]: k for k, w in WORKS.items() if "gg" in w}
C4_WORK = {w["c4"]: k for k, w in WORKS.items() if "c4" in w}
GG_LABEL = {3: "Sri Anandgiri", 4: "Sri Dhanpati", 5: "Sri Madhavacharya", 6: "Sri Neelkanth",
            7: "Sri Ramanujacharya", 8: "Sri Sridhara Swami", 9: "Sri Vedantadeshikacharya Venkatanatha",
            10: "Sri Abhinavgupta", 11: "Sri Jayatritha", 12: "Sri Madhusudan Saraswati", 13: "Sri Purushottamji",
            14: "Sri Shankaracharya", 15: "Sri Vallabhacharya"}
EXCLUDED = [
    {"src": "gita/gita commentary.json, author ids 1, 2, 16", "reason": "Hindi and English, not Sanskrit witnesses"},
    {"src": "vedanta-timeline/data/sources/_unverified_ocr/abhinavagupta_gitartha_sangraha.txt",
     "reason": "unverified OCR, marked not citable by its README; gita/gita holds the text"},
    {"src": "vedanta/jayatirtha_nyaya_sudha.txt", "reason": "comments on the Anuvyākhyāna, not on the Gītā"},
    {"src": "vedanta/gretil_bhg4comm_ch2.txt", "reason": "a duplicate of chapter 2 of gretil_bhg4comm_full.txt"},
]

# ------------------------------------------------------------------------------------------- verses
def verse_keys() -> list[str]:
    return [f"{c}.{v}" for c, n in enumerate(CHAPTER_LENGTHS, 1) for v in range(1, n + 1)]


def parse_locus(locus: str) -> tuple[int, int]:
    m = re.fullmatch(r"\s*(\d+)\.(\d+)\s*", str(locus))
    if not m:
        raise ValueError(f"malformed Gītā locus {locus!r}; expected 'C.V'")
    c, v = int(m[1]), int(m[2])
    if not (1 <= c <= 18 and 1 <= v <= CHAPTER_LENGTHS[c - 1]):
        raise ValueError(f"no BORI verse {locus!r}")
    return c, v


def vref(c: int, v: int) -> str:
    return f"{c}.{v}"


def vorder(ref: str) -> tuple[int, int]:
    c, v = ref.split(".")
    return int(c), int(v)


@functools.lru_cache(maxsize=None)
def vulgate_to_bori() -> dict[int, str]:
    """gita/gita record id (vulgate numbering) -> BORI 'C.V'. Vulgate 13.1 (Arjuna's question) has none."""
    return {L.gita_verse_id(c, v): vref(c, v) for c, n in enumerate(CHAPTER_LENGTHS, 1) for v in range(1, n + 1)}


def vulgate_ref_to_bori(c: int, v: int) -> str | None:
    """A verse number written in a gita/gita marker (vulgate numbering) -> BORI ref."""
    if c == 13:
        return None if v == 1 else vref(13, v - 1)
    if 1 <= c <= 18 and 1 <= v <= CHAPTER_LENGTHS[c - 1]:
        return vref(c, v)
    return None


@functools.lru_cache(maxsize=None)
def bori_hemistichs() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for r in L.bori_lines():
        if r["half"]:
            out.setdefault(vref(r["ch"], r["v"]), []).append(r["text"].replace(";", ""))
    return out


@functools.lru_cache(maxsize=None)
def bori_lines_units() -> dict[str, list[str]]:
    """Per verse, the hemistichs and, for triṣṭubh verses (BORI marks the quarter with ';'), the quarters:
    the units a commentary file may print one per line."""
    out: dict[str, list[str]] = {}
    for r in L.bori_lines():
        if r["half"]:
            k = vref(r["ch"], r["v"])
            out.setdefault(k, []).append(r["text"].replace(";", ""))
            if ";" in r["text"]:
                out[k] += [x.strip() for x in r["text"].split(";")]
    for k, hs in bori_hemistichs().items():
        if len(hs) > 1:
            out[k].append(" ".join(hs))       # a file may print the whole verse on one line
    return out


# ------------------------------------------------------------------------------------------- text
IAST_LETTERS = "a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣ"
WORD_RE = re.compile(rf"[{IAST_LETTERS}']+")
_DEVA_RE = re.compile(r"[ऀ-ॿ]")


@functools.lru_cache(maxsize=1)
def _sanscript():
    from indic_transliteration import sanscript
    return sanscript


def deva_to_iast(s: str) -> str:
    """Devanāgarī -> IAST. The Bengali sign U+09F7 used as a daṇḍa is mapped to '।' first."""
    sc = _sanscript()
    s = s.replace("৷", "।").replace("\xa0", " ")
    s = sc.transliterate(s, sc.DEVANAGARI, sc.IAST)
    return s


def nfc(s: str) -> str:
    s = re.sub(r"[\u00ad\u200b-\u200d\ufeff]", "", s)          # soft hyphens and zero-width marks
    s = unicodedata.normalize("NFC", s).replace("ṁ", "ṃ").replace("Ṁ", "Ṃ")
    s = re.sub(rf"(?<=[{IAST_LETTERS}])~(?=[{IAST_LETTERS}])", "ṃ", s)    # candrabindu written '~'
    s = s.replace("~", "")
    s = _DEVA_RE.sub("", s)                                              # stray nukta etc. left by transliteration
    return s


SIGLUM_RE = re.compile(r"\(([^()]*)\)")
_SIGLUM_LATIN = re.compile(r"(?:^|\s)(?:[SKNV]\??\d*|omits?|read|and|\?+N?)(?=\s|$|\?)")
_SIGLUM_OPEN = re.compile(r"\(\s*(?:[SKNV](?=[\s?\d])|\?)")


def extract_sigla(text: str, work: str) -> tuple[str, list[dict]]:
    """Move manuscript sigla and editorial notes out of the text. For Abhinavagupta every parenthetical that is
    not a citation (no digit) is an apparatus note; elsewhere only parentheticals naming a siglum (S, K, N, V)
    or an editorial verb (omits, read) are. A note whose ')' is lost runs to the next daṇḍa (at most 120
    characters)."""
    out, notes, pos = [], [], 0
    i = 0
    while i < len(text):
        if text[i] != "(":
            i += 1
            continue
        close = text.find(")", i)
        nxt_open = text.find("(", i + 1)
        balanced = close > 0 and (nxt_open < 0 or close < nxt_open)
        body = text[i + 1:close] if balanced else ""
        latin = balanced and _SIGLUM_LATIN.search(body) is not None
        cite = balanced and re.search(r"\d", body) and not latin
        is_note = latin or (balanced and work == "abhinava.gas" and not cite)
        end = close + 1 if balanced else -1
        if not balanced and _SIGLUM_OPEN.match(text, i):
            d = text.find("|", i)
            end = min(d if d > 0 else len(text), i + 120)
            body, is_note = text[i + 1:end], True
        if not is_note:
            i += 1
            continue
        out.append(text[pos:i])
        notes.append({"kind": "siglum", "at_raw": sum(len(x) for x in out), "note": re.sub(r"\s+", " ", body).strip()})
        pos = i = end
    out.append(text[pos:])
    return "".join(out), notes


_CITE_PAREN = re.compile(r"\(([^()]*\d[^()]*)\)")
_CITE_BRACKET = re.compile(r"\[(?!cite )([^\[\]]*\d[^\[\]]*)\]")
_CITE_BARE = re.compile(rf"(?<![\d.|])((?:[{IAST_LETTERS}]+\.\s?)*)(\d+(?:\.\d+)*\s?\|\s?\d+(?:\s?[|.]\s?\d+)*)(?!\d)(?!\s?\|\s?\d)")


def _cite_body(s: str) -> str:
    s = re.sub(r"\s*\|\s*", ".", s.strip())
    s = re.sub(r"(?<=[^\W\d_])0\s*", ". ", s)       # 'mu0 u0 2.1.9' (0 written for the abbreviation dot)
    return re.sub(r"\s+", " ", s).strip()


def rewrite_citations(text: str) -> tuple[str, int]:
    """Write every citation as [cite …] so that clause splitting at '|' never cuts it. Bare 'N|N' with no
    abbreviation, within the Gītā's chapter and verse ranges, is a Gītā citation (BhG)."""
    n = 0

    def paren(m):
        nonlocal n
        n += 1
        return f"[cite {_cite_body(m.group(1))}]"

    def bare(m):
        nonlocal n
        n += 1
        abbr = (m.group(1) or "").strip()
        nums = re.findall(r"\d+", m.group(2))
        if not abbr and len(nums) == 2 and 1 <= int(nums[0]) <= 18 and 1 <= int(nums[1]) <= 78:
            abbr = "BhG"
        pre = " " if m.start() > 0 and re.match(rf"[{IAST_LETTERS}]", text_ref[0][m.start() - 1]) else ""
        return f"{pre}[cite {(abbr + ' ') if abbr else ''}{'.'.join(nums)}]"

    text = _CITE_PAREN.sub(paren, text)
    text = _CITE_BRACKET.sub(paren, text)
    text_ref = [text]
    text = _CITE_BARE.sub(bare, text)
    text = re.sub(r"\[cite gītā ", "[cite BhG ", text)
    return text, n


def strip_hyphens(text: str) -> tuple[str, list[int]]:
    """Remove compound hyphens (a '-' between two letters); return the text and the member-boundary offsets."""
    out, members, i = [], [], 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "-" and 0 < i < n - 1 and re.match(rf"[{IAST_LETTERS}']", text[i - 1], re.I) \
                and re.match(rf"[{IAST_LETTERS}]", text[i + 1], re.I):
            members.append(sum(len(x) for x in out))
            i += 1
            continue
        out.append(ch)
        i += 1
    s = "".join(out)
    s = re.sub(r"\s*-{2,}\s*|\s+-\s+|\s+-$", " – ", s)
    return s, members


@dataclass
class Clean:
    text: str
    members_at: list[int]
    notes: list[dict]
    citations: int
    line_starts: list[tuple[int, int]]   # (offset in text, source line)


def clean_lines(lines: list[tuple[int | None, str]], script: str, work: str) -> Clean:
    """Clean a passage given as (source line number, raw text) pairs. Lines are cleaned one by one so that
    every character of the result keeps its source line; members are counted after joining."""
    parts, starts, notes, ncite, off = [], [], [], 0, 0
    for ln, raw in lines:
        s = raw
        if re.fullmatch(r"\s*=+\s*", s):
            continue
        s = s.replace("[*endnote]", "")
        if script == "deva":
            s = deva_to_iast(s)
        s = nfc(s).replace("\xa0", " ")
        s = re.sub(r"\(BhGR_p\d+\)|\(BhGR_[^)]*\)|\|\|BhGS?_[\d.-]+\|\||\|\|\s*BhG_[\d.]+", " ", s)
        s, sig = extract_sigla(s, work)
        s, nc = rewrite_citations(s)
        ncite += nc
        s = re.sub(r"[ \t\r\n]+", " ", s).strip()
        if not s:
            continue
        if parts:
            off += 1          # the joining space
        for x in sig:
            notes.append({**x, "at_raw": off + min(x["at_raw"], len(s))})
        starts.append((off, ln))
        parts.append(s)
        off += len(s)
    joined = " ".join(parts)
    text, members = strip_hyphens(joined)

    # members are offsets in the output; shift the line starts and notes from the joined text
    removed = [m + k for k, m in enumerate(members)]       # positions of removed '-' in the joined text

    def shift_joined(o: int) -> int:
        return o - bisect.bisect_left(removed, o)

    for x in notes:
        x["at"] = shift_joined(x.pop("at_raw"))
    starts = [(shift_joined(o), ln) for o, ln in starts]
    return Clean(text, members, notes, ncite, starts)


def norm_word(w: str) -> str:
    """Lower-case IAST word with sandhi-variable nasals before stops written ṃ, avagraha and hyphens removed."""
    w = unicodedata.normalize("NFC", w).lower().replace("ṁ", "ṃ")
    w = re.sub(r"['’\-]", "", w)
    w = re.sub(r"[ṅñṇnm](?=[kgcjṭḍtdpbśṣsh])", "ṃ", w)
    return w


def norm_final(w: str) -> str:
    """A word with its sandhi-variable final reduced to a class letter (for comparing copies and forms)."""
    w = norm_word(w)
    if len(w) >= 3 and w.endswith("o"):
        return w[:-1] + "aḥ"
    if w and w[-1] in "ḥsśṣr":
        return w[:-1] + "ḥ"
    if w and w[-1] in "mṃ":
        return w[:-1] + "ṃ"
    if w and w[-1] in "td":
        return w[:-1] + "t"
    if w and w[-1] in "kg":
        return w[:-1] + "k"
    if len(w) >= 3 and w[-1] == "y":
        return w[:-1] + "i"
    if len(w) >= 3 and w[-1] == "v":
        return w[:-1] + "u"
    return w


# ------------------------------------------------------------------------------------------- passages
@dataclass
class Passage:
    work: str
    covers: list[str]
    text: str
    src: str                       # "VT/<file>" or "GG"
    locus: str                     # "VT/<file>:L1-L2" or "GG#id[,id]"
    script: str
    avatarana: str | None = None
    members_at: list[int] = field(default_factory=list)
    line_starts: list[tuple[int, int]] = field(default_factory=list)
    variants: list[dict] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    copy: str = "primary"
    gg_ids: list[int] = field(default_factory=list)
    citations: int = 0

    def line_of(self, off: int) -> int | None:
        if not self.line_starts:
            return None
        k = bisect.bisect_right([o for o, _ in self.line_starts], off) - 1
        return self.line_starts[max(k, 0)][1]

    def locus_at(self, off: int) -> str:
        if self.src == "GG":
            return "GG#" + ",".join(map(str, self.gg_ids))
        ln = self.line_of(off)
        return f"{self.src}:{ln}" if ln else self.locus


def make_passage(work, covers, lines, script, src, locus, avatarana_lines=None, gg_ids=None, notes=None) -> Passage:
    c = clean_lines(lines, script, work)
    av = None
    if avatarana_lines:
        a = clean_lines(avatarana_lines, script, work)
        av = a.text or None
    p = Passage(work=work, covers=sorted(set(covers), key=vorder), text=c.text, src=src, locus=locus, script=script,
                avatarana=av, members_at=c.members_at, line_starts=c.line_starts, gg_ids=list(gg_ids or []),
                notes=list(notes or []), citations=c.citations)
    p.variants = [{"kind": "siglum", "at": x["at"], "note": x["note"]} for x in c.notes]
    return p


def _sim(a: str, b: str) -> float:
    a, b = re.sub(rf"[^{IAST_LETTERS}]", "", norm_word(a)), re.sub(rf"[^{IAST_LETTERS}]", "", norm_word(b))
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def is_verse_line(line_iast: str, refs: list[str]) -> bool:
    """True when the line is a hemistich of one of the verses `refs`: BORI similarity >= 0.7 and a length
    within 0.7-1.4 of that hemistich (a paraphrase in a comment is longer or shorter)."""
    hs = [h for r in refs for h in bori_lines_units().get(r, [])]
    core = re.sub(r"\|\|.*$|\(BhG.*$|BhG_.*$|॥.*$", "", line_iast)
    n = len(re.sub(rf"[^{IAST_LETTERS}]", "", norm_word(core)))
    if n < 12:
        return False
    for h in hs:
        m = len(re.sub(rf"[^{IAST_LETTERS}]", "", norm_word(h)))
        if 0.7 <= n / max(m, 1) <= 1.4 and _sim(core, h) >= 0.7:
            return True
    return False


def _uvaca(line_iast: str) -> bool:
    return bool(re.search(r"uvāca\s*[-–|]*\s*$", line_iast.strip()))


@functools.lru_cache(maxsize=None)
def vt_lines(key: str) -> list[str]:
    p = VT_DIR / VT_FILES[key]
    if not p.exists():
        raise FileNotFoundError(f"commentary source missing: {p}")
    return p.read_text(encoding="utf-8").split("\n")


def _split_mula(lines: list[tuple[int, str]], refs: list[str], script: str) -> tuple[list, list]:
    """Split a segment that ends with a verse quotation into (introduction lines, verse lines): walk back from
    the end over verse lines (and a speaker line)."""
    k = len(lines)
    seen_verse = False
    while k > 0:
        ln, raw = lines[k - 1]
        iast = deva_to_iast(raw) if script == "deva" else raw
        if not iast.strip():
            k -= 1
            continue
        if is_verse_line(iast, refs):
            seen_verse = True
            k -= 1
            continue
        if seen_verse and _uvaca(iast) and len(iast.strip()) < 40:
            k -= 1
            continue
        break
    return lines[:k], lines[k:]


def _segments(L_: list[str], events: list[tuple[int, str, list[str]]], first_line: int, last_line: int):
    """Yield (event, lines-before-event) where lines run from the previous event's line (exclusive)."""
    prev = first_line - 1
    for ev in events:
        ln = ev[0]
        seg = [(i + 1, L_[i]) for i in range(prev + 1, ln + 1)]
        yield ev, seg
        prev = ln


def read_sankara_vt() -> list[Passage]:
    """GRETIL/GGM Śaṅkara: verse quotations end ||BhG_C.V||, comments end ||BhGS_C.V(-W)||."""
    L_ = vt_lines("sankara")
    src = "VT/" + VT_FILES["sankara"]
    ev = []
    for i, l in enumerate(L_):
        for m in re.finditer(r"\|\|BhG_(\d+)\.(\d+)\|\|", l):
            ev.append((i, "M", [vref(int(m[1]), int(m[2]))]))
        for m in re.finditer(r"\|\|BhGS_(\d+)\.(\d+)(?:-(\d+))?\|\|", l):
            c, a = int(m[1]), int(m[2])
            b = int(m[3]) if m[3] else a
            ev.append((i, "C", [vref(c, x) for x in range(a, b + 1)]))
    return _assemble_tagged("sankara.gbh", L_, ev, src, "iast", first_ref=(2, 11))


def read_ramanuja_vt() -> list[Passage]:
    """GRETIL Rāmānuja: verse quotations end '|| BhG_C.V', comments end '(BhGR_C.V(-W))'; page tags
    '(BhGR_pNNN)' close extra paragraphs."""
    L_ = vt_lines("ramanuja")
    src = "VT/" + VT_FILES["ramanuja"]
    ev = []
    last_ch = 1
    for i, l in enumerate(L_):
        for m in re.finditer(r"\|\|\s*BhG_(\d+)\.(\d+)\s*$", l):
            ev.append((i, "M", [vref(int(m[1]), int(m[2]))]))
            last_ch = int(m[1])
        for m in re.finditer(r"\(BhGR_(\d+)\.(\d+)(?:a|ab)?(?:-{1,2}(\d+))?\)", l):
            c, a = int(m[1]), int(m[2])
            b = int(m[3]) if m[3] else a
            if c != last_ch:          # '(BhGR_1.40)' for 10.40, '(BhGR_1.7-19)' for 7.19: trust the running chapter
                if a == last_ch and m[3]:
                    a = b = int(m[3])
                c = last_ch
            if 1 <= c <= 18 and a <= CHAPTER_LENGTHS[c - 1]:
                ev.append((i, "C", [vref(c, x) for x in range(a, min(b, CHAPTER_LENGTHS[c - 1]) + 1)]))
        if re.search(r"\(BhGR_p\d+\)", l):
            ev.append((i, "P", []))
    ev.sort(key=lambda e: e[0])
    return _assemble_tagged("ramanuja.gbh", L_, ev, src, "iast")


def _assemble_tagged(work, L_, events, src, script, first_ref=None) -> list[Passage]:
    """Common assembly for files with verse-quotation events (M), comment-closing events (C) and extra
    paragraph events (P). Text before a quotation is the introduction of that verse; text between a quotation
    and a closing tag is the comment. A comment with no closing tag (missing on disk) runs to the next
    quotation and is noted."""
    out: list[Passage] = []
    pending_intro: list = []
    last_m: str | None = None
    last_comment: Passage | None = None
    for (ln, kind, refs), seg in _segments(L_, events, 0, len(L_)):
        if kind == "M":
            ref = refs[0]
            intro, _verse = _split_mula(seg, [ref], script)
            if last_m is not None:
                # no closing tag since the previous quotation: that text is the previous verse's comment, up to
                # a chapter colophon when the new quotation opens a chapter (the rest introduces the new verse)
                body = [x for x in intro if x[1].strip()]
                col = [k for k, x in enumerate(body) if COLOPHON.search(x[1])]
                if col:
                    pending_intro += body[col[-1] + 1:]
                    body = body[:col[0]]
                if body and sum(len(x[1]) for x in body) > 40:
                    p = make_passage(work, [last_m], body, script, src, f"{src}:{body[0][0]}-{body[-1][0]}",
                                     notes=["closing tag missing on disk; the comment runs to the next quotation "
                                            "and may include the next verse's introduction"])
                    out.append(p)
                    last_comment = p
                intro = []
            pending_intro += intro
            last_m = ref
        elif kind == "C":
            body = [x for x in seg if x[1].strip()]
            covers = list(refs)
            if last_m and last_m not in covers:
                covers.append(last_m)
            if first_ref and vorder(covers[0]) < first_ref:
                pending_intro, last_m = [], None
                continue
            av = [x for x in pending_intro if x[1].strip()]
            p = make_passage(work, covers, body, script, src, f"{src}:{body[0][0] if body else ln + 1}-{ln + 1}",
                             avatarana_lines=av or None)
            if p.text:
                out.append(p)
                last_comment = p
            pending_intro, last_m = [], None
        else:   # P: an extra paragraph; it continues the last comment when it opens with a pratīka of that verse
            body = [x for x in seg if x[1].strip()]
            if not body:
                continue
            if last_m is not None:
                p = make_passage(work, [last_m], body, script, src, f"{src}:{body[0][0]}-{body[-1][0]}")
                out.append(p)
                last_comment, last_m = p, None
                continue
            head = body[0][1][:60]
            if last_comment and _opens_with_pratika(head, last_comment.covers):
                extra = make_passage(work, last_comment.covers, body, script, src, "")
                _append(last_comment, extra, body)
            else:
                pending_intro += body
    for p in out:
        if p.avatarana:
            p.avatarana = _strip_colophon(p.avatarana)
    return _merge_same(out)


def _strip_colophon(s: str) -> str | None:
    """Drop a chapter colophon ('iti śrīmat… adhyāyaḥ') from the head of an introduction."""
    m = list(re.finditer(r"(?:'|a)dhyāyaḥ\s*(?:\|\|)?", s))
    if m and re.search(r"iti śrīmat|iti śrī", s[:m[-1].start()]):
        s = s[m[-1].end():]
    return s.strip() or None


COLOPHON = re.compile(r"iti śrīmat|iti śrī-|'dhyāyaḥ\s*(?:\|\||$)|adhyāyaḥ\s*(?:\|\||$)|dhyāyaḥ\s*॥|इति\s*श्रीमद्")


def _merge_same(out: list[Passage]) -> list[Passage]:
    """Consecutive passages of one work with the same covers are one comment (closed by a page tag, then by
    the verse tag)."""
    res: list[Passage] = []
    for p in out:
        if res and res[-1].covers == p.covers and res[-1].src == p.src:
            q = res[-1]
            off = len(q.text) + 1
            q.text = q.text + " " + p.text
            q.members_at += [m + off for m in p.members_at]
            q.line_starts += [(o + off, ln) for o, ln in p.line_starts]
            q.variants += [_shift_variant(v, off) for v in p.variants]
            q.locus = f"{q.src}:{q.locus.rsplit(':', 1)[-1].split('-')[0]}-{p.locus.rsplit('-', 1)[-1]}"
            q.notes += [n for n in p.notes if n not in q.notes]
            continue
        res.append(p)
    return res


def _shift_variant(v: dict, off: int) -> dict:
    at = v["at"]
    return {**v, "at": [at[0] + off, at[1] + off] if isinstance(at, list) else at + off}


def _append(p: Passage, extra: Passage, body):
    off = len(p.text) + 1
    p.text = p.text + " " + extra.text
    p.members_at += [m + off for m in extra.members_at]
    p.line_starts += [(o + off, ln) for o, ln in extra.line_starts]
    p.variants += [_shift_variant(v, off) for v in extra.variants]
    a, b = p.locus.rsplit(":", 1)[-1].split("-")
    p.locus = f"{p.src}:{a}-{body[-1][0]}"


def _opens_with_pratika(head: str, refs: list[str]) -> bool:
    m = re.match(rf"\s*([{IAST_LETTERS}']+)\s+(?:iti|ity)\b", head)
    if not m:
        return False
    w = norm_final(m.group(1))
    return any(norm_final(p["pada"]) == w for r in refs for p in L.verse_padas(*vorder(r)))


MADHVA_TAG = re.compile(r"॥\s*(\d+(?: \d)?)(?:\s*[-,]\s*(\d+))?\s*॥")     # also '॥1 0॥' (a split 10)


def read_madhva_vt() -> list[Passage]:
    """srimadhvyasa Madhva (Devanāgarī). Every verse and every comment ends with a tag ॥NN॥; the tag pattern
    ॥\\s*(\\d+)(?:\\s*-\\s*(\\d+))?\\s*॥ (with ',' accepted as a range mark, and a split '10' written '1 0')
    parses the spaced and ranged forms.
    Each tagged segment is classified as the verse quotation (BORI similarity) or as comment."""
    L_ = vt_lines("madhva")
    src = "VT/" + VT_FILES["madhva"]
    heads = []
    for ch in range(1, 19):
        idx = [i for i, l in enumerate(L_) if L._madhva_head(ch).search(l)]
        if not idx:
            raise ValueError(f"Madhva chapter {ch} heading not found in {src}")
        heads.append(idx[0])
    out: list[Passage] = []
    for ch in range(1, 19):
        s, e = heads[ch - 1], (heads[ch] if ch < 18 else len(L_))
        ev = []
        for i in range(s, e):
            if re.search(r"इति\s*श्रीमद्|[ध्द]्यायः\s*॥", L_[i]):
                continue      # colophon: its ॥7॥ is the chapter number
            for m in MADHVA_TAG.finditer(L_[i]):
                a = int(m[1].replace(" ", ""))
                b = int(m[2]) if m[2] else a
                if 1 <= a <= b <= CHAPTER_LENGTHS[ch - 1]:
                    ev.append((i, "T", [vref(ch, x) for x in range(a, b + 1)]))
        prev = s
        pending_intro: list = []
        chunks = []
        for i, kind, refs in ev:
            seg = [(k + 1, L_[k]) for k in range(prev + 1 if prev != s else s + 1, i + 1)]
            prev = i
            text = deva_to_iast(" ".join(x[1] for x in seg))
            text = re.sub(r"॥.*?॥|\|\|.*?\|\|", " ", text)
            intro, verse = _split_mula(seg, refs, "deva")
            if verse and len(verse) >= 1 and sum(len(x[1].strip()) for x in intro) < 0.5 * len(text) + 1 \
                    and all(_madhva_verse_like(x[1], refs) for x in verse if x[1].strip()):
                chunks.append(("M", refs, intro, verse))
            else:
                chunks.append(("C", refs, seg, []))
        # assemble: introductions before a verse; comments with covers; then split a comment that also
        # comments on the next verse when that verse has no comment of its own
        commented = {r for k, refs, *_ in chunks if k == "C" for r in refs}
        for k, refs, a, b in chunks:
            if k == "M":
                pending_intro += [x for x in a if x[1].strip()]
                continue
            body = [x for x in a if x[1].strip()]
            if not body:
                continue
            nxt = vref(ch, vorder(refs[-1])[1] + 1)
            parts = _madhva_split_next(body, nxt) if nxt in bori_hemistichs() and nxt not in commented else None
            av = [x for x in pending_intro if not _uvaca(deva_to_iast(x[1]))]
            if parts:
                b1, b2 = parts
                p1 = make_passage("madhva.gbh", refs, b1, "deva", src, f"{src}:{b1[0][0]}-{b1[-1][0]}",
                                  avatarana_lines=av or None)
                p2 = make_passage("madhva.gbh", [nxt], b2, "deva", src, f"{src}:{b2[0][0]}-{b2[-1][0]}",
                                  notes=[f"split from the comment closed ॥{vorder(refs[-1])[1]:02d}॥: it comments on "
                                         f"{nxt} (pratīka), which has no comment of its own"])
                out += [p1, p2]
            else:
                out.append(make_passage("madhva.gbh", refs, body, "deva", src, f"{src}:{body[0][0]}-{body[-1][0]}",
                                        avatarana_lines=av or None))
            pending_intro = []
    for p in out:
        p.text = re.sub(r"\s*(?:\|\|\s*\d+(?:\s*[-,]\s*\d+)?\s*\|\||॥\s*\d+[^॥]*॥)\s*", " ", p.text).strip()
    return [p for p in out if p.text]


def _madhva_verse_like(raw: str, refs: list[str]) -> bool:
    iast = deva_to_iast(raw)
    return is_verse_line(iast, refs) or (_uvaca(iast) and len(iast.strip()) < 40)


def _madhva_split_next(body, nxt: str):
    """If a comment contains a pratīka 'X iti' whose X opens a hemistich of verse `nxt`, return the body split
    at the start of that sentence."""
    firsts = {norm_final(h.split()[0]) for h in bori_hemistichs()[nxt]}
    for j, (ln, raw) in enumerate(body):
        iast = deva_to_iast(raw)
        for m in re.finditer(rf"([{IAST_LETTERS}]+?)(?:iti|ity)\b", iast):
            w = m.group(1)
            if norm_final(w) in firsts or norm_final(w + "m") in firsts:
                # the sentence starts after the last daṇḍa before the pratīka
                k = iast.rfind("|", 0, m.start())
                deva_cut = _deva_offset_of_iast_cut(raw, k + 1) if k >= 0 else 0
                first = body[:j] + ([(ln, raw[:deva_cut])] if deva_cut > 0 else [])
                second = [(ln, raw[deva_cut:])] + body[j + 1:]
                if first and second and any(x[1].strip() for x in first):
                    return first, second
    return None


def _deva_offset_of_iast_cut(raw: str, iast_cut: int) -> int:
    """The Devanāgarī offset whose transliteration prefix has length >= iast_cut (cut at a daṇḍa)."""
    for i in range(len(raw) + 1):
        if len(deva_to_iast(raw[:i])) >= iast_cut:
            return i
    return len(raw)


# ---------------------------------------------------------------- GRETIL four-commentary file
C4_HEAD = re.compile(r"^bhg (\d+)\.(\d+)(?:-(\d+))?\s*$")
C4_LABEL = re.compile(r"^\s*(śrīdhara|madhusūdana|viśvanātha|baladeva)ḥ?\s*[-:–]\s?(.*)$")
C4_NUM = re.compile(r"\|\|\s*(\d+)(?:-(\d+))?\s*\|\|\s*$")


def _match_bori(line: str, ch: int, near: int) -> str | None:
    """The BORI verse (same chapter, within ±4 of `near`) one of whose hemistichs this mūla line is."""
    core = re.sub(r"\|\|.*$", "", line)
    if len(re.sub(rf"[^{IAST_LETTERS}]", "", core)) < 12 or _uvaca(core):
        return None
    best, score = None, 0.0
    for v in range(max(1, near - 4), min(CHAPTER_LENGTHS[ch - 1], near + 4) + 1):
        for h in bori_lines_units().get(vref(ch, v), []):
            n1 = len(re.sub(rf"[^{IAST_LETTERS}]", "", norm_word(core)))
            n2 = len(re.sub(rf"[^{IAST_LETTERS}]", "", norm_word(h)))
            if not 0.7 <= n1 / max(n2, 1) <= 1.4:
                continue
            s = _sim(core, h)
            if s > score:
                best, score = vref(ch, v), s
    return best if score >= 0.7 else None


def read_4comm() -> tuple[list[Passage], dict[str, list[str]], dict, list[dict]]:
    """GRETIL four-commentary file. Sections open with 'bhg C.V(-W)'; each holds the verse, then one block
    per commentator. Verses with no heading of their own sit inside the previous section (their verse lines
    end ||N||); they are detected and split off. Section verses are mapped to BORI by matching each mūla
    line against the BORI hemistichs, which also absorbs chapter 1's different half-verse division.
    Returns (passages, mūla lines per BORI verse with their hyphenation, stats, no_comment entries)."""
    L_ = vt_lines("4comm")
    src = "VT/" + VT_FILES["4comm"]
    sections = []      # {ch, head, mula: [(ln, text)], blocks: [[who, [(ln, text)]]]}
    cur = None
    for i, raw in enumerate(L_, 1):
        m = C4_HEAD.match(raw)
        if m:
            cur = {"ch": int(m[1]), "head": int(m[2]), "mula": [], "blocks": []}
            sections.append(cur)
            continue
        if cur is None:
            continue
        m = C4_LABEL.match(raw)
        if m:
            cur["blocks"].append([m.group(1), [(i, m.group(2))]])
            continue
        if not raw.strip():
            continue
        if not cur["blocks"]:
            cur["mula"].append((i, raw))
            continue
        nm = C4_NUM.search(raw)
        if nm:
            n = int(nm.group(1))
            heads = _section_numbers(cur)
            if n > max(heads) and _match_bori(raw, cur["ch"], n):
                # an unheaded verse: its lines are the tail of the current block that match BORI
                blk = cur["blocks"][-1][1]
                mula = [(i, raw)]
                while blk and _match_bori(blk[-1][1], cur["ch"], n) and len(mula) < 4:
                    mula.insert(0, blk.pop())
                cur = {"ch": cur["ch"], "head": n, "mula": mula, "blocks": [], "unheaded": True}
                sections.append(cur)
                continue
        cur["blocks"][-1][1].append((i, raw))
    out, mula_by_verse, stats = [], {}, {"sections": len(sections), "unheaded": 0, "remapped": 0}
    no_comment: list[dict] = []
    for s in sections:
        covers = []
        for ln, raw in s["mula"]:
            r = _match_bori(raw, s["ch"], s["head"])
            if r:
                covers.append(r)
                mula_by_verse.setdefault(r, []).append(raw)
        covers = sorted(set(covers), key=vorder)
        if not covers:
            continue
        stats["unheaded"] += bool(s.get("unheaded"))
        if covers != [vref(s["ch"], x) for x in _section_numbers(s)]:
            stats["remapped"] += 1
        for who, blk in s["blocks"]:
            body = [(ln, re.sub(r"\|\|\s*\d+(?:-\d+)?\s*\|\|\s*$", "", t)) for ln, t in blk]
            body = [x for x in body if x[1].strip()]
            if not body:
                continue
            if re.fullmatch(r"\s*nothing\.?\s*", " ".join(t for _, t in body)):
                for r in covers:
                    no_comment.append({"work": C4_WORK[who], "verse": r, "locus": f"{src}:{blk[0][0]}",
                                       "reason": "the file reads 'nothing.'"})
                continue
            p = make_passage(C4_WORK[who], covers, body, "iast", src, f"{src}:{blk[0][0]}-{blk[-1][0]}")
            if p.text:
                out.append(p)
    return out, mula_by_verse, stats, no_comment


def _section_numbers(s) -> list[int]:
    nums = [int(m.group(1)) for _, raw in s["mula"] for m in [C4_NUM.search(raw)] if m]
    return nums or [s["head"]]


# ---------------------------------------------------------------- gita/gita
GG_MARK = re.compile(r"^\s*।{1,3}\s*(\d+)\.(\d+)(?:\s*(?:--|-|–)?\s*(\d+)\.(\d+))?\s*।{0,2}\s*")
GG_PLACEHOLDER = re.compile(r"did not comment|No commentary|Sanskrit Commentary By", re.I)
GG_INTERNAL_MARK = re.compile(r"।{2,3}\s*(\d+)\.(\d+)(?:\s*(?:--|-|–)?\s*(\d+)\.(\d+))?(?:\s*।{1,2}|(?=\s))")


@functools.lru_cache(maxsize=1)
def gg_records() -> list[dict]:
    if not GG_FILE.exists():
        raise FileNotFoundError(f"commentary source missing: {GG_FILE}")
    return json.loads(GG_FILE.read_text(encoding="utf-8"))


def read_gg(author_id: int) -> tuple[list[Passage], list[dict]]:
    """One author of gita/gita commentary.json. Placeholders and English stubs become no_comment entries; a
    record identical to its predecessor, or marked with a range, is one grouped passage with `covers`.
    Śaṅkara's (and Rāmānuja's) next-verse introduction at the end of a record moves to the next verse's
    `avatarana`. Deśika's records are cut without regard to verses, so his text is re-joined and re-split at
    its own verse markers; his 7.1 comment, which follows the six-chapter introduction, is split from it."""
    work = GG_WORK[author_id]
    v2b = vulgate_to_bori()
    recs = sorted((r for r in gg_records() if r["author_id"] == author_id and r["lang"] == "sanskrit"),
                  key=lambda r: r["verse_id"])
    no_comment: list[dict] = []
    if author_id == 9:
        recs = _desika_stream(recs)
    items = []          # [ref, covers, body, id]
    for r in recs:
        ref = v2b.get(r["verse_id"])
        if ref is None:
            no_comment.append({"work": work, "verse": None, "locus": f"GG#{r['id']}",
                               "reason": "vulgate 13.1 (Arjuna's question) is not a BORI verse"})
            continue
        t = r["description"]
        m = GG_MARK.match(t)
        body = t[m.end():] if m else t
        if GG_PLACEHOLDER.search(body) or not _DEVA_RE.search(body):
            no_comment.append({"work": work, "verse": ref, "locus": f"GG#{r['id']}",
                               "reason": "placeholder: " + re.sub(r"\s+", " ", body.strip())[:80]})
            continue
        covers = [ref] + [x for x in r.get("extra_refs", []) if x and vorder(x)[0] == vorder(ref)[0]]
        if m and m.group(3):
            a = vulgate_ref_to_bori(int(m[1]), int(m[2]))
            b = vulgate_ref_to_bori(int(m[3]), int(m[4]))
            if a and b and vorder(a)[0] == vorder(b)[0]:
                c = vorder(a)[0]
                covers = [vref(c, x) for x in range(vorder(a)[1], vorder(b)[1] + 1)]
                if ref not in covers:
                    covers.append(ref)
        items.append([ref, covers, body, r["id"]])
    # group identical neighbours
    grouped: list[list] = []
    for it in items:
        same_range = grouped and len(it[1]) > 1 and set(it[1]) == set(grouped[-1][1])
        if grouped and (_same_text(grouped[-1][2], it[2]) or same_range):
            g = grouped[-1]
            g[1] = sorted(set(g[1]) | set(it[1]), key=vorder)
            g[3].append(it[3])
            if len(it[2]) > len(g[2]):
                g[2] = it[2]                       # copies of one group comment: keep the fuller one
            continue
        grouped.append([it[0], list(it[1]), it[2], [it[3]]])
    # trailing introductions (Śaṅkara, Rāmānuja): text after the record's last double daṇḍa / 'āha'
    tails: dict[str, tuple[str, int]] = {}
    if author_id in (14, 7):
        for g in grouped:
            body, tail = _split_trailing_intro(g[2], author_id)
            if tail:
                last = max(g[1], key=vorder)
                c, v = vorder(last)
                if v < CHAPTER_LENGTHS[c - 1]:
                    tails[vref(c, v + 1)] = (tail, g[3][0])
                    g[2] = body
    out = []
    for ref, covers, body, ids in grouped:
        av = None
        first = min(covers, key=vorder)
        notes = []
        if first in tails:
            av = [(None, tails[first][0])]
            notes.append(f"avatarana moved from the end of GG#{tails[first][1]}")
        p = make_passage(work, covers, [(None, body)], "deva", "GG", "GG#" + ",".join(map(str, ids)),
                         avatarana_lines=av, gg_ids=ids, notes=notes)
        if author_id == 9 and first == "7.1":
            _desika_split_intro(p)
        if p.text:
            out.append(p)
    return out, no_comment


def _same_text(a: str, b: str) -> bool:
    na = re.sub(r"\s+", "", GG_MARK.sub("", a))
    nb = re.sub(r"\s+", "", GG_MARK.sub("", b))
    return na == nb and len(na) > 0


def _split_trailing_intro(body: str, author_id: int) -> tuple[str, str | None]:
    t = body.rstrip()
    if author_id == 14:
        k = t.rfind("।।")
        if k > 0:
            tail = t[k + 2:].strip()
            if tail and _DEVA_RE.search(tail) and len(tail) < 600 and not re.fullmatch(r"[\d.\s।]+", tail):
                return t[:k + 2], tail
    else:
        k = t.rfind("।")
        tail = t[k + 1:].strip() if k > 0 else ""
        if tail and re.search(r"(?:आह|उच्यते)\s*$", tail) and len(tail) < 400:
            return t[:k + 1], tail
    return body, None


def _desika_stream(recs: list[dict]) -> list[dict]:
    """Re-join Deśika's records (dropping exact repeats) and re-cut them at his own verse markers."""
    text_parts, owner, extra = [], [], {}
    prev = None
    v2b = vulgate_to_bori()
    for r in recs:
        t = r["description"]
        if prev is not None and _same_text(prev, t):
            # a group comment copied onto the next verse: that verse is covered by the kept copy
            extra.setdefault(owner[-1]["id"], []).append(v2b.get(r["verse_id"]))
            continue
        prev = t
        text_parts.append(t)
        owner.append(r)
    stream = "".join(text_parts)
    starts = [0]
    for t in text_parts[:-1]:
        starts.append(starts[-1] + len(t))
    out = []
    marks = list(GG_INTERNAL_MARK.finditer(stream))
    for j, m in enumerate(marks):
        end = marks[j + 1].start() if j + 1 < len(marks) else len(stream)
        ref = vulgate_ref_to_bori(int(m[1]), int(m[2]))
        if ref is None:
            continue
        k = bisect.bisect_right(starts, m.start(1)) - 1
        k2 = bisect.bisect_right(starts, max(end - 1, m.start())) - 1
        ids = sorted({owner[x]["id"] for x in range(k, k2 + 1)})
        c, v = vorder(ref)
        more = [x for i in ids for x in extra.get(i, []) if x]
        out.append({"author_id": 9, "lang": "sanskrit", "verse_id": L.gita_verse_id(c, v), "id": ids[0],
                    "ids": ids, "description": stream[m.start():end], "extra_refs": more})
    # keep one record per verse id (a range marker repeated in the stream is a group)
    seen, res = set(), []
    for r in out:
        key = (r["verse_id"], r["description"][:200])
        if key in seen:
            continue
        seen.add(key)
        res.append(r)
    return res


DESIKA_ANCHORS = {"7.1": "atha bhajanīyatayā"}


def _desika_split_intro(p: Passage) -> None:
    """Deśika's 7.1 passage opens with his comment on Rāmānuja's introduction to the middle six chapters;
    his comment on the verse begins at 'atha bhajanīyatayā'. The part before is the avatarana."""
    k = p.text.find(DESIKA_ANCHORS["7.1"])
    if k > 0:
        p.avatarana = p.text[:k].strip()
        p.text = p.text[k:]
        p.members_at = [m - k for m in p.members_at if m >= k]
        p.variants = [{**x, "at": x["at"] - k} for x in p.variants if x["at"] >= k]
        p.notes.append("hand split (Deśika 7.1/7.2): the six-chapter introduction is the avatarana; the verse "
                       "comment begins at 'atha bhajanīyatayā'")


def read_yamuna() -> dict[int, dict]:
    """Yāmuna's Gītārthasaṃgraha: YGas_5 … YGas_22 summarise chapters 1 … 18."""
    L_ = vt_lines("yamuna")
    src = "VT/" + VT_FILES["yamuna"]
    out = {}
    for i, l in enumerate(L_):
        m = re.search(r"\|\|\s*YGas_(\d+)\s*$", l)
        if m and 5 <= int(m[1]) <= 22:
            ch = int(m[1]) - 4
            prev = L_[i - 1] if i and L_[i - 1].strip() else L_[i - 2]
            txt = nfc(prev.strip() + " " + l[:m.start()].strip() + " ||")
            out[ch] = {"work": "yamuna.gas", "locus": f"{src}:{i}-{i + 1}", "text": txt.replace("|| ||", "||")}
    return out


# ------------------------------------------------------------------------------------------- collation
_CONS = "kgcjṭḍtdpbṅñṇnmyrlvśṣsh"


def _cmp_string(text: str) -> tuple[str, list[int]]:
    """The text as a letter string for collation, with the source offset of every kept letter. Spacing,
    hyphens and punctuation are dropped, an avagraha is read as the 'a' it elides, and the sandhi-variable
    sounds are reduced to a class: visarga, and s/ś/ṣ/r ending a word or before a consonant -> H, a word-final
    -o -> aH, a nasal before a consonant -> M. Copies that only space, join or sandhi words differently then
    compare equal."""
    chars: list[tuple[str, int, bool]] = []          # (letter, offset, ends a word)
    for i, ch in enumerate(text):
        c = ch.lower()
        if c == "'":
            c = "a"
        if re.match(rf"[{IAST_LETTERS}]", c):
            nxt = text[i + 1] if i + 1 < len(text) else " "
            chars.append((c, i, not re.match(rf"[{IAST_LETTERS}]", nxt.lower())))
    out, pos = [], []
    for k, (c, i, final) in enumerate(chars):
        nxt = chars[k + 1][0] if k + 1 < len(chars) else ""
        if c == "ḥ" or (c in "sśṣr" and final) or (c in "śṣ" and nxt in _CONS):
            c = "H"
        elif c == "o" and final and k > 0:
            out.append("a")
            pos.append(i)
            c = "H"
        elif final and c in "yv" and k > 0:
            c = "i" if c == "y" else "u"
        elif final and c in "tdjcl":
            c = "T"
        elif final and c in "kg":
            c = "K"
        elif c in "mṃnṅñṇ" and (not nxt or nxt in _CONS) and nxt not in "yrlvh" + "mṃnṅñṇ":
            c = "M"
        out.append(c)
        pos.append(i)
    return "".join(out), pos


def _vsandhi(t: str) -> str:
    t = re.sub(r"[aā][aā]", "ā", t)
    t = re.sub(r"[aā][iī]", "e", t)
    t = re.sub(r"[aā][uū]", "o", t)
    t = re.sub(r"[iī][iī]", "ī", t)
    return re.sub(r"[uū][uū]", "ū", t)


def _word_span(text: str, a: int, b: int) -> tuple[int, int]:
    while a > 0 and text[a - 1] not in " |":
        a -= 1
    while b < len(text) and text[b] not in " |":
        b += 1
    return a, b


def _with_members(p: Passage, a: int, b: int) -> str:
    s = p.text[a:b]
    for m in sorted((m for m in p.members_at if a < m < b), reverse=True):
        s = s[:m - a] + "-" + s[m - a:]
    return s


def collate(primary: Passage, other: Passage) -> list[dict]:
    """Differences of `other` (gita/gita copy) against `primary`, each with the word context in both."""
    a, apos = _cmp_string(primary.text)
    b, bpos = _cmp_string(other.text)
    if not a or not b:
        return []
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    out = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        pa = apos[i1] if i1 < len(apos) else len(primary.text)
        pb = apos[i2 - 1] + 1 if i2 > i1 else pa
        qa = bpos[j1] if j1 < len(bpos) else len(other.text)
        qb = bpos[j2 - 1] + 1 if j2 > j1 else qa
        s1, e1 = _word_span(primary.text, pa, max(pb, pa))
        s2, e2 = _word_span(other.text, qa, max(qb, qa))
        x, y = a[max(i1 - 1, 0):i2 + 1], b[max(j1 - 1, 0):j2 + 1]
        kind = "sandhi-split" if _vsandhi(x) == _vsandhi(y) else "reading"
        if kind == "sandhi-split":                       # show the word before, where the copies divide
            s1, _ = _word_span(primary.text, max(s1 - 2, 0), max(s1 - 2, 0))
            s2, _ = _word_span(other.text, max(s2 - 2, 0), max(s2 - 2, 0))
        if (i2 - i1) + (j2 - j1) > 400:
            kind = "large"
        v = {"kind": kind, "copy": other.locus, "at": [s1, e1], "this": _with_members(primary, s1, e1)[:300],
             "other": other.text[s2:e2][:300]}
        if not out or (out[-1]["at"], out[-1]["other"]) != (v["at"], v["other"]):
            out.append(v)
    return out


# ------------------------------------------------------------------------------------------- library
@dataclass
class Library:
    passages: list[Passage]
    by_verse: dict[str, list[int]]
    no_comment: list[dict]
    yamuna: dict[int, dict]
    mula4: dict[str, list[str]]
    stats: dict


@functools.lru_cache(maxsize=1)
def library() -> Library:
    """Load every source once: primaries (VT files, 4comm) and gita/gita copies; choose one copy per work and
    verse; collate the other copy into variants."""
    t0 = time.time()
    stats: dict = {}
    vt = {"sankara.gbh": read_sankara_vt(), "ramanuja.gbh": read_ramanuja_vt(), "madhva.gbh": read_madhva_vt()}
    c4, mula4, st4, nc4 = read_4comm()
    stats["4comm"] = st4
    for p in c4:
        vt.setdefault(p.work, []).append(p)
    gg, no_comment = {}, list(nc4)
    for aid in sorted(GG_WORK):
        ps, nc = read_gg(aid)
        gg[GG_WORK[aid]] = ps
        no_comment += nc
    passages: list[Passage] = []
    collated = 0
    for work in WORKS:
        if work == "yamuna.gas":
            continue
        prim = vt.get(work, [])
        sec = gg.get(work, [])
        covered = {r for p in prim for r in p.covers}
        for p in prim:
            passages.append(p)
        for q in sec:
            if covered.intersection(q.covers):
                # collate with the primary passage that shares most verses
                best = max((p for p in prim if set(p.covers) & set(q.covers)),
                           key=lambda p: len(set(p.covers) & set(q.covers)))
                best.variants += collate(best, q)
                if q.avatarana and not best.avatarana:
                    best.avatarana = q.avatarana
                best.notes.append(f"collated with {q.locus}")
                best.gg_ids += q.gg_ids
                collated += 1
                rest = [r for r in q.covers if r not in covered]
                if rest:      # the gita/gita copy also covers verses the primary lacks
                    q2 = Passage(**{**q.__dict__, "covers": rest, "variants": list(q.variants),
                                    "notes": q.notes + ["primary copy lacks these verses"]})
                    passages.append(q2)
            else:
                passages.append(q)
    seen, uniq, by_key = set(), [], {}
    for p in passages:
        key = (p.work, tuple(p.covers), p.text)
        if key in seen:
            stats["identical_dropped"] = stats.get("identical_dropped", 0) + 1
            continue
        seen.add(key)
        k2 = (p.work, p.src, tuple(p.covers))
        if k2 in by_key:
            # two blocks of one source carry the same verse tag (a tagging slip on disk): one passage
            q = by_key[k2]
            off = len(q.text) + 1
            q.text = q.text + " " + p.text
            q.members_at += [m + off for m in p.members_at]
            q.line_starts += [(o + off, ln) for o, ln in p.line_starts]
            q.variants += [_shift_variant(v, off) for v in p.variants]
            q.gg_ids += [i for i in p.gg_ids if i not in q.gg_ids]
            q.notes.append(f"joined with {p.locus}: two blocks on disk carry the same verse tag")
            q.locus = f"{q.locus}; {p.locus}"
            stats["same_tag_blocks_joined"] = stats.get("same_tag_blocks_joined", 0) + 1
            continue
        by_key[k2] = p
        uniq.append(p)
    passages = uniq
    stats["collated_pairs"] = collated
    by_verse: dict[str, list[int]] = {k: [] for k in verse_keys()}
    for i, p in enumerate(passages):
        for r in p.covers:
            if r in by_verse:
                by_verse[r].append(i)
    stats["load_seconds"] = round(time.time() - t0, 1)
    return Library(passages, by_verse, no_comment, read_yamuna(), mula4, stats)


# ------------------------------------------------------------------------------------------- verse units
PARTICLES = {"ca", "eva", "hi", "tu", "api", "vā", "na", "iti", "iva", "khalu", "nu", "ha", "u", "sma"}
PRONOUN_FORMS = {"aham", "mām", "mā", "me", "mayi", "mayā", "mama", "mat", "tvam", "tvām", "te", "tava", "tvayi",
                 "tvayā", "tat", "yat", "sa", "saḥ", "sā", "tam", "tām", "tān", "ye", "yā", "yaḥ", "idam", "iyam",
                 "ayam", "asya", "asmi", "vayam", "naḥ", "vaḥ", "kim", "kaḥ", "yathā", "tathā", "yayā", "tayā",
                 "yena", "tena", "teṣu", "eṣu", "tāni", "imāni", "ime", "ete", "etat", "etad", "tasmin", "yasmin"}
_PART_F = {norm_final(x) for x in PARTICLES}
_PRON_F = {norm_final(x) for x in PRONOUN_FORMS}
VOWELS = "aāiīuūṛṝeo"


@dataclass
class Unit:
    """One word of the verse as the commentaries may name it.
    forms: sandhi-restored whole forms of its content parts (compared with norm_final);
    pforms: forms of pronoun parts, matched only inside a paraphrase of the verse;
    particles: particle parts, matched only as 'X-kāra' / 'X-śabda';
    stems: stem -> member label (None when the stem is the whole word)."""
    token: int
    tokens: list[int]
    pada: str
    forms: set[str]
    pforms: set[str]
    particles: set[str]
    stems: dict[str, str | None]

    @property
    def kind(self) -> str:
        if self.forms or self.stems:
            return "content"
        return "pronoun" if self.pforms else "particle"


def _restore(word: str) -> list[str]:
    """Sandhi-restored citation forms of a word (external sandhi only)."""
    p = norm_word("a" + word[1:] if word.startswith("'") else word)
    if not p:
        return []
    forms = {p}
    if p.startswith("ch") and len(p) > 3:
        forms.add("ś" + p[2:])
    if p.endswith("r"):
        forms.add(p[:-1] + "ḥ")
    if len(p) >= 3 and p.endswith("o"):
        forms.add(p[:-1] + "aḥ")
    if p[-1] in "śsṣ":
        forms.add(p[:-1] + "ḥ")
    if p[-1] in "dcjnl" and len(p) >= 3:
        forms.add(p[:-1] + "t")
    if p.endswith("ṃ"):
        forms.add(p[:-1] + "m")
    if p.endswith("y") and len(p) >= 2:
        forms.add(p[:-1] + "i")
    if p.endswith("v") and len(p) >= 2:
        forms.add(p[:-1] + "u")
    if p[-1] in "aā" and len(p) >= 4:
        forms.add(p + "ḥ")                       # visarga lost before a voiced sound (bhāvā rājasāḥ)
    return sorted(forms)


@functools.lru_cache(maxsize=1)
def _kosha():
    _splitter()
    from vidyut.kosha import Kosha
    return Kosha(str(VIDYUT_DATA / "kosha"))


@functools.lru_cache(maxsize=None)
def kosha_stems(form: str) -> tuple[str, ...]:
    """Prātipadikas Vidyut's kosha gives for an inflected IAST form (empty when unknown)."""
    sp, to, back = _splitter()
    out = []
    for e in _kosha().get(to(form)):
        pe = getattr(e, "pratipadika_entry", None)
        pr = getattr(pe, "pratipadika", None)
        txt = getattr(pr, "text", None)
        if txt:
            out.append(back(txt))
    return tuple(dict.fromkeys(out))


def _known(form: str) -> bool:
    return any(len(_kosha().get(_splitter()[1](f))) for f in _restore(form))


FUSION_WORDS = {"ca", "na", "iti", "eva", "api", "iva", "tu", "hi", "iha", "iyam", "idam", "ayam", "aham", "asmi",
                "atha", "atra", "evam", "eṣaḥ", "eṣa", "etat", "ete", "ime", "imāḥ", "imam", "imām", "u"}
_FUSION_F = {norm_final(x) for x in FUSION_WORDS}
# personal pronoun forms that fuse with a following vocative or noun (mayānagha, tvayaitad)
_FUSED_PRON_F = {norm_final(x) for x in ("mayā", "tvayā", "mama", "tava", "me", "te", "mām", "tvām")}


@functools.lru_cache(maxsize=None)
def vowel_split(word: str) -> tuple[tuple[str, ...], str]:
    """Parts of a pada fused by vowel sandhi, by Vidyut's sandhi splitter. Returns (parts, how):
    - how "words": a function word is fused with a neighbour (caiva -> ca, eva; yayedaṃ -> yayā, idam;
      apareyam -> aparā, iyam): one part is in FUSION_WORDS and the other is a form in Vidyut's kosha; or a
      personal pronoun before a known word of four letters or more (mayānagha -> mayā, anagha);
    - how "members": a compound unknown to the kosha splits at a vowel junction into a stem of 4+ letters
      ending in a/ā and a known form of 5+ letters (dharmāviruddhaḥ -> dharma, aviruddhaḥ);
    - how "whole": no split. The second part is split again (at most three parts)."""
    sp, to, back = _splitter()
    w0 = norm_word("a" + word[1:] if word.startswith("'") else word)
    if not re.fullmatch(rf"[{IAST_LETTERS}]+", w0):
        return (w0,), "whole"
    w = to(w0)
    whole_known = _known(w0)
    for i in range(1, len(w)):
        for s in sp.split_at(w, i):
            a, b = back(s.first), back(s.second)
            if not a or not b or a[-1] not in VOWELS + "ṃḥ" or b[0] not in VOWELS:
                continue
            fa, fb = norm_final(a), norm_final(b)
            if (fa in _FUSION_F and _known(b)) or (fb in _FUSION_F and _known(a)) or \
                    (fa in _FUSION_F and len(vowel_split(b)[0]) > 1) or \
                    (fa in _FUSED_PRON_F and len(b) >= 4 and _known(b)):    # mayānagha -> mayā, anagha
                rest, how = vowel_split(b)
                return ((a,) + (rest if how == "words" else (b,))), "words"
    if not whole_known or len(w0) >= 9:
        for i in range(1, len(w)):
            for s in sp.split_at(w, i):
                a, b = back(s.first), back(s.second)
                if len(a) >= 4 and a[-1] in "aā" and len(b) >= 7 and b[0] in "aāiīuūeo" and \
                        (_known(b) or (b[0] == "a" and _known(b[1:])) or
                         (_known(a) and len(a) >= 5 and len(b) >= 7 and b[0] == "a" and b[1] not in VOWELS)) \
                        and norm_final(b) not in _FUSION_F:
                    return (a, b), "members"
    return (w0,), "whole"


def _hyphen_members(ref: str, padas: list[dict]) -> dict[int, list[str]]:
    """Compound members of each pada from the hyphenated GRETIL verse text (four-commentary file)."""
    lines = library().mula4.get(ref, [])
    words = []
    for l in lines:
        l = re.sub(r"\|\|.*$", "", l)
        words += [w for w in re.split(r"\s+", nfc(l).strip()) if re.search(rf"[{IAST_LETTERS}]", w)]
    out: dict[int, list[str]] = {}
    flat = [(norm_word(w), w) for w in words]
    j = 0
    for p in padas:
        target = norm_word(p["pada"])
        for k in range(j, min(j + 3, len(flat))):
            if flat[k][0] == target or _sim(flat[k][0], target) > 0.85:
                if "-" in flat[k][1]:
                    out[p["i"]] = [norm_word(x) for x in flat[k][1].split("-") if x]
                j = k + 1
                break
    return out


def _vrddhi_back(s: str) -> list[str]:
    """Undo a first-syllable vṛddhi (taddhita bases: pāṇḍava <- pāṇḍu, kaunteya <- kunti)."""
    out = []
    for a, bs in (("ā", ["a"]), ("ai", ["i", "e"]), ("au", ["u", "o"])):
        k = s.find(a)
        if 0 < k <= 3 and all(c not in VOWELS for c in s[:k]):
            out += [s[:k] + b + s[k + len(a):] for b in bs]
    return out


_A_ENDINGS = ("ānām", "āṇām", "ebhyaḥ", "ābhyām", "ābhiḥ", "asya", "ena", "eṇa", "āya", "āni", "āṇi", "eṣu", "aiḥ",
               "āt", "ān", "ām", "āḥ", "aḥ", "am", "e", "ā", "au")
_I_ENDINGS = ("īnām", "īṇām", "ibhiḥ", "iṣu", "ayaḥ", "iḥ", "im", "īn", "ī", "au")
_U_ENDINGS = ("ūnām", "ūṇām", "ubhiḥ", "uṣu", "avaḥ", "uḥ", "um", "ūn", "ū", "au")


def _stems_of(form: str) -> list[str]:
    """Candidate nominal stems of an inflected form: every reading of its ending as an a-, i- or u-stem
    ending (āśrayaḥ -> āśraya, āśri). A form with no recognised ending is its own stem."""
    f = norm_final(form)
    f = f[:-1] + "m" if f.endswith("ṃ") else f
    out = []
    for ends, vowel in ((_A_ENDINGS, "a"), (_I_ENDINGS, "i"), (_U_ENDINGS, "u")):
        for e in ends:
            if f.endswith(e) and len(f) - len(e) >= 2:
                out.append(f[: -len(e)] + vowel)
                break
    return out or [f]


def _stem_of(form: str) -> str:
    return _stems_of(form)[0]


def _classify(part: str) -> str:
    part = "a" + part[1:] if part.startswith("'") else part
    fs = {norm_final(x) for x in _restore(part)} | {norm_final(part)}
    if fs & _PART_F:
        return "particle"
    if fs & _PRON_F or len(norm_word(part)) <= 2:
        return "pronoun"
    return "content"


@functools.lru_cache(maxsize=None)
def verse_units(ref: str) -> tuple[list[dict], list[Unit]]:
    """The verse's padas (BORI) and the units the commentaries name: each pada with its sandhi-restored forms,
    its vowel-sandhi parts (Vidyut), its stems (Vidyut kosha prātipadikas and the stripped ending), its
    compound members (GRETIL hyphenation) and derived forms (cvi -ībhūta, taddhita bases). 'kaś cid' and the
    like are one unit."""
    c, v = parse_locus(ref)
    padas = L.verse_padas(c, v)
    if not padas:
        raise ValueError(f"no BORI text for {ref}")
    hy = _hyphen_members(ref, padas)
    units: list[Unit] = []
    skip = set()
    for p in padas:
        i = p["i"]
        if i in skip:
            continue
        pada = p["pada"]
        nxt = padas[i + 1] if i + 1 < len(padas) else None
        if nxt and norm_word(nxt["pada"]) in ("cid", "cit", "cin", "cana", "ciṃ") and nxt["half"] == p["half"]:
            skip.add(i + 1)
            head = re.sub(r"[ḥsśṃm]$", "", norm_word(pada))
            forms = {norm_final(head + x) for x in ("ścit", "ścid", "ścin", "cit", "ṃcit", "ccit")}
            units.append(Unit(i, [i, i + 1], pada + " " + nxt["pada"], forms, set(), set(), {}))
            continue
        parts, how = vowel_split(pada)
        if how == "members" and hy.get(i):
            parts, how = (pada,), "whole"          # the GRETIL hyphenation gives the members
        forms, pforms, particles, stems = set(), set(), set(), {}
        if how == "members":
            forms |= {norm_final(x) for x in _restore(pada)}
            for m in parts:
                for f in _restore(m):
                    for st in kosha_stems(f) + (_stem_of(f) if f != m or m[-1] not in "aā" else m,):
                        if len(norm_word(st)) >= 3:
                            stems.setdefault(norm_word(st), norm_word(parts[0] if m == parts[0] else _stem_of(m)))
            for st in _stems_of(pada):
                stems.setdefault(st, None)
            parts = ()
        for part in parts:
            cls = _classify(part)
            restored = _restore(part)
            if cls == "particle":
                particles |= {norm_final(x) for x in restored}
                continue
            if cls == "pronoun":
                pforms |= {norm_final(x) for x in restored}
                continue
            forms |= {norm_final(x) for x in restored}
            whole = len(parts) == 1
            for f in restored:
                for st in kosha_stems(f) + tuple(_stems_of(f)):
                    st = norm_word(st)
                    if len(st) >= 3 and (len(st) >= len(norm_word(f)) - 4):
                        stems.setdefault(st, None if whole else norm_word(part))
        hm = hy.get(i, [])
        for k in range(2, len(hm)):                         # kāma-rāga-vivarjitam: kāmarāga names the first two
            joined = "".join(hm[:k])
            if joined[-1:] in "aāiīuū":
                stems.setdefault(joined, joined)
        for m in hm:
            if len(m) < 3 or _classify(m) != "content":
                continue
            st = _stem_of(m) if m[-1] not in "aāiīuū" else m
            stems.setdefault(st, st)
            for alt in _stems_of(m)[1:]:
                stems.setdefault(alt, st)
            for f in _restore(m):
                for ks in kosha_stems(f):
                    stems.setdefault(norm_word(ks), st)
        for s in list(stems):
            if s[:1] == "a" and len(s) >= 7 and s[1] not in VOWELS and _known(s[1:]):    # privative: asaṃśaya
                stems.setdefault(s[1:], s[1:])
            if s.endswith("bhūta") and len(s) > 6 and s[-6] == "a":          # cvi: jīvabhūta / jīvībhūta
                stems.setdefault(s[:-6] + "ībhūta", stems[s] or s)
            if s.endswith(("ava", "eya", "aka")) and len(s) >= 6:            # taddhita: pāṇḍava <- pāṇḍu
                for b in [s[:-3]] + _vrddhi_back(s[:-3]):
                    stems.setdefault(b + {"ava": "u", "eya": "i", "aka": "a"}[s[-3:]], s)
        units.append(Unit(i, [i], pada, forms, pforms, particles, stems))
    return padas, units


# ------------------------------------------------------------------------------------------- matching
ENDINGS = set("""
 a aḥ as aś aṣ ar o am aṃ an ena eṇa āya āt ād asya e ay au āv āḥ ās āś āṣ ār ā ān āṃs āni āṇi aiḥ ais aiś air ai ebhyaḥ ebhyas ebhyo
 ānām āṇām eṣu ābhyām ābhyāṃ ayoḥ ayos ayor ām āṃ āyāḥ āyās āyai āyām āyāṃ āsu ābhiḥ ābhis ābhir ābhyaḥ ābhyo eti ety ena
 i iḥ is iś ir im iṃ inā iṇā aye eḥ es eś er ī īḥ īn ayaḥ ayas ayo ibhiḥ ibhis ibhir ibhyaḥ īnām īṇām iṣu yā ye yāḥ yām yāṃ yai yāḥ
 u uḥ us uś ur um uṃ unā uṇā ave oḥ os or ū ūḥ ūn avaḥ avas avo ubhiḥ ubhyaḥ ūnām ūṇām uṣu vā ve vāḥ vām
 īti īty iti ity ūti
""".split()) | {""}
ENDINGS |= {e[:-1] + "ṃ" for e in ENDINGS if e.endswith("m")}
DISPUTE = [
    (r"apākartum|apākartuṃ|nirāsārtham|nirāsārthaṃ|nirastam|nirastaṃ|nirākṛtam|pratyuktam|pratyuktaṃ|parāstam", None),
    (r"(?<!pr)(?<!up)ayukt(?:am|aṃ|ā|aḥ)\b|\bna yuktam|anupapannam|anupapannaṃ|asaṃgatam|nirarthak", None),
    (r"ajānānāḥ|\biti kecit|\bity eke\b|\bkecit tu\b|\bkecid āhuḥ|\bkecid vadanti|\banye tu\b|\bapare tu\b|"
     r"\baparas tu\b|\bvyācakṣate\b|iti cen na|\bity anye\b|\bity apare\b|ityanye|ityapare|ityeke", None),
    (r"kleśo 'tiricyate|kleśo'tiricyate|\bupekṣyam\b|upekṣyaṃ", None),
    (r"vyākhyātavān|vyākhyātavantaḥ|ityekadeśinaḥ|iti pare\b", None),
]
AGAINST = [(r"śāṃ\.?\s*bhā|\(śāṃ\.|\[cite śāṃ|śāṃ\.\]|\bśaṃ\.\]|\[cite śaṃ\.?\]|bhāṣyakār", "sankara.gbh"),
           (r"\brā\.\s*bhā|rāmānuj", "ramanuja.gbh"), (r"bhāskar", "bhaskara (not in the library)"),
           (r"ānandatīrth|madhvācārya", "madhva.gbh"), (r"śrīdhar", "sridhara.sub"),
           (r"māyāvād", "Advaita (unnamed)")]
VIGRAHA = re.compile(r"\b(?:yasya|yasyāḥ|yasmin|yasyāṃ|yasyām|yena|yayā|yeṣāṃ|yeṣām|yābhyām|tābhyāṃ|tābhyām|tena|tayā|"
                     r"tasmin|tasya|tasmāt)\b")
DERIVATION = re.compile(r"dhātu|pratyay|vyutpatti|\bitivat\b|yaugik|rūḍh|nirukt|śabdasya|śabdaḥ|śabdena|śabdo\b|"
                        r"\bkarttari\b|\bkartari\b|\bbhāve\b|kṛdant|taddhit|samāsa|\bupasarga")
CONSTRUAL = re.compile(r"kriyāviśeṣaṇ|viśeṣaṇ|sambandh|saṃbandh|anvay|adhyāhār|\bśeṣaḥ|ṣaṣṭhī|saptamī|pañcamī|"
                       r"nirdhāraṇ|kartṛ|karman[iī]|\bvākya")
STOP = {"he", "cet", "ced", "ityanena", "anena", "ityādi", "ityādinā", "rūpam", "rūpaṃ",
        "iti", "ity", "ca", "tu", "eva", "hi", "api", "vā", "āha", "arthaḥ", "ity arthaḥ", "bhāvaḥ", "atra", "tatra",
        "punaḥ", "evaṃ", "evam", "ucyate", "uktam", "uktaṃ", "yathā", "tathā", "iva", "na", "saḥ", "sa", "san"}
FORMULA_PREV = {"iti", "ity", "ayaṃ", "atrāyaṃ", "ayam", "atrāyam", "ityayaṃ"}
FORMULA_WORDS = {"bhāvaḥ", "arthaḥ", "abhiprāyaḥ", "āśayaḥ", "tātparyam", "tātparyaṃ"}
_FORMULA_F = {norm_final(x) for x in FORMULA_WORDS}


@functools.lru_cache(maxsize=1)
def _splitter():
    if str(VIDYUT_SITE) not in sys.path:
        sys.path.append(str(VIDYUT_SITE))
    try:
        from vidyut.sandhi import Splitter
        from vidyut.lipi import transliterate, Scheme
    except ImportError as e:
        raise FileNotFoundError(f"Vidyut is required for commentary segmentation ({VIDYUT_SITE}): {e}")
    sp = Splitter.from_csv(str(VIDYUT_DATA / "sandhi/rules.csv"))
    to = lambda s: transliterate(s, Scheme.Iast, Scheme.Slp1)      # noqa: E731
    back = lambda s: transliterate(s, Scheme.Slp1, Scheme.Iast)    # noqa: E731
    return sp, to, back


VIDYUT_STATS = {"calls": 0, "hits": 0}


INSIDE_PREFIXES = {"a", "an", "nis", "niḥ", "nir", "niś", "ni", "vi", "su", "sa", "dur", "duḥ", "duṣ", "ati", "abhi",
                   "pra", "sam", "saṃ", "ā", "upa", "pari", "anu", "ava"}


def _continues(word: str, stem: str) -> bool:
    """The word opens with the stem and goes on as a compound (vijñānapadārtham), across a vowel sandhi
    (kāmarāgādeḥ = kāmarāga + ādeḥ), or with an abstract suffix (jīvatvam)."""
    if len(stem) >= 5 and word.startswith(stem) and len(word) > len(stem) + 2:
        return True
    nxt = word[len(stem) - 1:len(stem)]
    joins = {"a": "āeo", "ā": "āeo", "i": "ī", "ī": "ī", "u": "ū", "ū": "ū"}
    if len(stem) >= 5 and stem[-1] in joins and word.startswith(stem[:-1]) and len(word) > len(stem) + 2 \
            and nxt and nxt in joins[stem[-1]]:
        return True
    return len(stem) >= 4 and word.startswith(stem) and word[len(stem):len(stem) + 2] in ("tv", "tā")


def _fold(s: str) -> str:
    """Vowel length folded (ā->a, ī->i, ū->u): for typos of length in the e-texts."""
    return s.translate(str.maketrans("āīū", "aiu"))


@dataclass
class Hit:
    unit: int            # index into units
    member: str | None
    how: str             # exact | stem | member | vidyut
    pratika: bool        # the word carries iti (a pratīka)


class Matcher:
    """Matches a commentary word to a unit of the verse, in this order:
    1. exact: the word (or the word less a fused iti) is a sandhi-restored form of the unit;
    2. stem: the word starts with a stem's base and the rest is an inflectional ending, or (stems of 5+
       letters) the word starts with the whole stem and continues a compound;
    3. inside: a stem of 6+ letters occurs inside the word (a later compound member);
    4. vidyut: Vidyut's sandhi splitter separates a unit form fused with its neighbour (teṣvahaṃ ->
       teṣu + aham) or a stem fused after another word (śāstrārthenāviruddhaḥ -> … + aviruddhaḥ).
    Pronoun units match only by exact form; particle units only as 'X-kāra' / 'X-śabda'."""

    def __init__(self, units: list[Unit]):
        self.units = units
        self.exact: dict[str, int] = {}
        self.pron: dict[str, int] = {}
        self.prefix: dict[str, list[tuple[int, str, str | None]]] = {}
        self.inside: list[tuple[str, int, str]] = []
        self.exact_all: dict[str, list[int]] = {}
        self.pron_all: dict[str, list[int]] = {}
        for k, u in enumerate(units):
            for f in u.forms:
                self.exact.setdefault(f, k)
                self.exact_all.setdefault(f, []).append(k)
            for f in u.pforms:
                self.pron.setdefault(f, k)
                self.pron_all.setdefault(f, []).append(k)
            for f in u.particles:
                for suf in ("kāra", "śabda"):                    # cakāraḥ, caśabdaḥ: the particle named
                    self.prefix.setdefault(f + suf[:-1], []).append((k, f + suf, None))
            for st, mem in u.stems.items():
                base = st[:-1] if st[-1:] in "aāiīuū" and len(st) >= 4 else st
                if len(base) >= 3:
                    self.prefix.setdefault(base, []).append((k, st, mem))
                if len(base) >= 6:
                    self.inside.append((base, k, mem or st))
        self.maxlen = max((len(x) for x in self.prefix), default=0)
        # forms of 6+ letters also match with vowel length confused (bhavāḥ for bhāvāḥ, madaśrayaḥ)
        self.folded = {_fold(f): k for f, k in self.exact.items() if len(f) >= 6}

    @staticmethod
    def candidates(word: str) -> list[tuple[str, bool]]:
        w = norm_word(word)
        out = [(w, False)]
        for suf, reps in (("eti", ["a"]), ("ety", ["a"]), ("īti", ["i", "ī"]), ("īty", ["i", "ī"]),
                          ("ūti", ["u", "ū"]), ("āviti", ["au"]), ("iti", [""]), ("ity", [""])):
            if w.endswith(suf) and len(w) - len(suf) >= 2:
                out += [(w[: -len(suf)] + r, True) for r in reps]
                break
        if "'" in word:
            head = norm_word(word.split("'")[0])
            if head and head != w:
                out.append((head, False))
        return out

    RANK = {"exact": 0, "pronoun": 1, "phrase": 1, "phrase-part": 1, "fuzzy": 2, "stem": 3, "member": 4, "inside": 5,
            "vidyut": 6, "also": 7}

    def match(self, word: str) -> Hit | None:
        hits = self.match_all(word)
        return hits[0] if hits else None

    def match_all(self, word: str, _also: bool = True) -> list[Hit]:
        """Every unit the word may name, best reading per unit, best first."""
        cands = self.candidates(word)
        w = cands[0][0]
        if len(w) < 2:
            return []
        found: dict[int, Hit] = {}

        def add(h: Hit):
            if h.unit not in found or self.RANK[h.how] < self.RANK[found[h.unit].how]:
                found[h.unit] = h

        for c, prat in cands:
            f = norm_final(c)
            for k in self.exact_all.get(f, []):                # a word the verse uses twice names both
                add(Hit(k, None, "exact", prat))
            for k in self.pron_all.get(f, []):
                add(Hit(k, None, "pronoun", prat))
        for c, prat in cands:
            for n in range(min(len(c), self.maxlen), 2, -1):
                for (k, st, mem) in self.prefix.get(c[:n], []):
                    rest = c[n:]
                    if st.endswith(("kāra", "śabda")):
                        ok = True
                    elif n == 3:
                        ok = rest in ENDINGS or (len(st) == 4 and _continues(c, st) and c[4:6] in ("tv", "tā"))
                    else:
                        ok = rest in ENDINGS or _continues(c, st)
                    if ok:
                        add(Hit(k, mem, "stem" if mem is None else "member", prat))
        if not found:
            k = self.folded.get(_fold(norm_final(w)))
            if k is not None:
                add(Hit(k, None, "fuzzy", cands[0][1]))
        # a commentary compound of two verse words (sāttvikabhāvāḥ): the second is named too
        for h in list(found.values()):
            if h.how in ("stem", "member") and _also:
                st = next((st for n in range(min(len(w), self.maxlen), 2, -1)
                           for (k2, st, _m) in self.prefix.get(w[:n], []) if k2 == h.unit and w.startswith(st)), None)
                if st and len(w) - len(st) >= 4:
                    for h2 in self.match_all(w[len(st):], _also=False):
                        if h2.unit != h.unit and h2.how in ("exact", "stem", "fuzzy", "member"):
                            found.setdefault(h2.unit, Hit(h2.unit, h2.member, "also", False))
        prat_any = any(pr for _c, pr in cands)
        if not found:
            for base, k, mem in self.inside:
                i = w.find(base, 1)
                if 0 < i and w[:i] in INSIDE_PREFIXES:          # nis-saṃśayam: after an upasarga or negation only
                    add(Hit(k, mem, "inside", prat_any))
        if not found:
            h = self._vidyut(cands[-1][0] if prat_any else w)
            if h:
                h.pratika = prat_any
                add(h)
                if h.how in ("vidyut", "pronoun") and h.member is None:
                    # the same form for another unit (a word the verse uses twice)
                    for f, ks in list(self.exact_all.items()) + list(self.pron_all.items()):
                        if h.unit in ks:
                            for k2 in ks:
                                if k2 != h.unit and set(self.units[k2].forms | self.units[k2].pforms) == \
                                        set(self.units[h.unit].forms | self.units[h.unit].pforms):
                                    add(Hit(k2, None, h.how, prat_any))
        return sorted(found.values(), key=lambda h: (self.RANK[h.how], -len(self.units[h.unit].pada)))

    def _vidyut(self, w: str) -> Hit | None:
        """Vidyut's sandhi splitter on a word no other rule matched: a verse form fused with the next word
        (first part), a verse form fused after a word (last part, vowel or visarga junction), or a stem of
        6+ letters opening the second part. Two fused pronoun units are one phrase hit (teṣvahaṃ)."""
        tries = []
        for f, k in list(self.exact.items()) + list(self.pron.items()):
            if len(f) >= 3 and w.startswith(f[:-1]) and len(w) > len(f) + 1:
                tries.append(("first", f, k, None))
            if 3 <= len(f) and len(w) > len(f) and w.endswith(f[1:]) and f[0] in VOWELS:
                tries.append(("last", f, k, None))
        for b, lst in self.prefix.items():
            if len(b) >= 5:
                for (k, st, mem) in lst:
                    if w.find(b[1:], 1) > 0:
                        tries.append(("second", b, k, mem or (st if mem is not None else None)))
        if not tries or not re.fullmatch(rf"[{IAST_LETTERS}]+", w):
            return None                                        # Vidyut takes plain IAST letters only
        sp, to, back = _splitter()
        ws = to(w)
        got: list[Hit] = []
        for side, key, k, mem in tries:
            if side == "second" and got:
                break
            VIDYUT_STATS["calls"] += 1
            if side == "first":
                n = len(to(key))
                idxs = range(max(1, n - 2), min(len(ws), n + 2))
            elif side == "last":
                n = len(ws) - len(to(key))
                idxs = range(max(1, n - 1), min(len(ws), n + 2))
            else:
                n = len(to(w[:w.find(key[1:], 1)]))
                idxs = range(max(1, n - 2), min(len(ws), n + 1))
            how = "vidyut" if self.units[k].kind == "content" else "pronoun"
            hit = None
            for i in idxs:
                for s in sp.split_at(ws, i):
                    a, b = back(s.first), back(s.second)
                    sandhi = bool(a and b) and ((a[-1] in VOWELS and b[0] in VOWELS) or
                                                (a[-1] in "ḥsr" and a != back(ws[:i])))
                    if side == "first" and norm_final(a) == key:
                        hit = Hit(k, None, how, False)
                    elif side == "last" and sandhi and norm_final(b) == key:
                        hit = Hit(k, None, how, False)
                    elif side == "second" and sandhi and b.startswith(key) and \
                            any(b[len(key):].startswith(e) for e in ENDINGS):
                        hit = Hit(k, mem, how, False)
                    if hit:
                        break
                if hit:
                    break
            if hit:
                VIDYUT_STATS["hits"] += 1
                if side == "second":
                    return hit
                got.append(hit)
        units_got = {h.unit for h in got}
        if len(units_got) >= 2 and all(h.how == "pronoun" for h in got):
            toks = sorted(self.units[u].token for u in units_got)
            if toks[-1] - toks[0] <= 4:
                h = Hit(max(units_got, key=lambda u: self.units[u].token), None, "phrase", False)
                h.run = toks
                return h
        return got[0] if got else None


# ------------------------------------------------------------------------------------------- gloss cutting
# A gloss is cut at the commentator's own markers and kept only while it is about its word: Sanskrit
# commentary glosses a word by a word in the same case (udapāne kṣudrajalāśaye; te tubhyam), by a
# vigraha (āsaktaṃ mano yasya saḥ), or by a sentence it closes with 'ity arthaḥ'.
GLOSS_SEP = re.compile(r"[–=?;]")                 # 'X – Y', 'X = Y': a later dash or '=' starts another pair
# the relative forms of a bahuvrīhi vigraha (… yasya saḥ); the nominative yaḥ/yat is more often a clause
RELATIVE = {"yasya", "yasyāḥ", "yasmin", "yasyāṃ", "yasyām", "yena", "yayā", "yeṣāṃ", "yeṣām", "yāsāṃ", "yāsām",
            "yābhyāṃ", "yābhyām", "yasmāt", "yasmād", "yatra", "yaiḥ", "yebhyaḥ", "yeṣu"}
RELATIVE_NOM = {"yo", "yaḥ", "yā", "yat", "yad", "ye", "yāni", "yān", "yam", "yaṃ"}   # only with a correlative after
CORRELATIVE = {"sa", "saḥ", "so", "sā", "tat", "tad", "te", "tāḥ", "tāni", "tam", "taṃ", "tām", "tāṃ", "tasya", "tena",
               "tasmin", "teṣāṃ", "teṣām", "tān", "tathā", "tādṛśaḥ", "tādṛśaṃ", "tādṛk", "tatra", "evam", "evaṃ"}
CONNECTIVE = {"ca", "vā", "eva", "api", "tu", "iva", "hi", "cāpi", "caiva", "vai", "athavā", "yadvā", "ādi", "ādayaḥ",
              "punaḥ", "punar"}
# what a fused word may continue with that is not a gloss: iti, a 'word'/'term' label, an abstract suffix
_FUSED_MARKER = re.compile(r"(?:iti|ity|īti|īty|eti|ety|ūti|śabd|pad|tv|tā|arth|ādi|mity|miti|vā$)")


# a pratīka that cites the word as a word ('tuśabdaḥ', 'vrataśabdaḥ', 'anantavīryeti', 'proktapadam')
_CITED = re.compile(r"(?:śabd|pada|padasya|padena|iti|īti|eti|ūti)[a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]*$")


def _fused_gloss(word: str, form: str, pada: str, verse_forms: set[str]) -> bool:
    """A commentary word that is the verse form fused by sandhi with its gloss (kāryam avaśyakartavyam
    written kāryamavaśyakartavyaṃ; atrāsminn arthe): the rest after the form is a word of four letters or
    more, not iti or a 'word' label at the junction, not another word of the verse, not a verb, and in the
    same case as the verse word or in the nominative, the commentators' citation form (vibhāvasur agniḥ for
    vibhāvasau); an indeclinable verse word takes any nominal."""
    raw = unicodedata.normalize("NFC", word).lower().replace("ṁ", "ṃ")
    w = norm_word(word)
    if not w.startswith(form):
        form = form.rstrip("ḥṃm")                  # niṣṭhāḥ -> niṣṭhā: the visarga is not in the fused word
    if not w.startswith(form[:-1]):
        return False
    for cut in (len(form) - 1, len(form), len(form) + 1):
        if _FUSED_MARKER.match(w[cut:cut + 4] if cut >= 0 else w):
            return False
    rest = w[len(form):]
    merged = w[len(form) - 1:len(form)] in tuple("āīūeo") and form[-1:] in tuple("aāiīuū") and \
        w[len(form) - 1] != form[-1]
    if not (rest[:1] in tuple("aāiīuūeo") or merged or
            (rest[:1] == "r" and form.endswith(("u", "i")) and rest[1:2] in tuple("aāiīuūeo"))):
        return False                             # a compound (karma-mātram, jñāna-svarūpam), not two words
    if rest[:1] == "r" and len(rest) > 4 and rest[1] in "aāiīuūeo":
        rest = rest[1:]                          # vibhāvasur agniḥ: the visarga as r before a vowel
    k = raw.find("'")
    if 0 < k and len(norm_word(raw[:k])) in (len(form) - 1, len(form)):
        rest = "a" + norm_word(raw[k + 1:])      # loke'smin: the avagraha is an elided a
    if rest[:1] in "āīū" and form[-1:] in "aāiīuū" and not morph(_strip_iti(rest)):
        rest = {"ā": "a", "ī": "i", "ū": "u"}[rest[0]] + rest[1:]     # anaghāpāpa: anagha + apāpa
    rest = _strip_iti(rest)
    if len(rest) < 4 or norm_final(rest) in verse_forms or _verbal(rest) or \
            re.match(r"(?:eva|ev|api|cā|ca|tu|hi|iti|ity|eti|ety)", rest):
        return False
    mr, mp = morph(rest), morph(pada)
    if not mr:
        return False
    return not mp or all(t[0] == "avy" for t in mp) or _agrees(mr, mp) or \
        any(t[0] == "sup" and t[1] == "praTamA" for t in mr) and not any(t[0] == "tin" for t in mr)
_FINITE = re.compile(r"(?:stu|syāt|syuḥ|bhavet|bhavati|bhavanti|asti|santi|karoti|kurute|āha|āhuḥ|ucyate|ityāha)$")


def _strip_iti(w: str) -> str:
    """A pratīka without its fused iti: mayīti -> mayi, pārtheti -> pārtha, yuñjanniti -> yuñjan."""
    w = norm_word(w)
    for suf, add in (("īti", "i"), ("ūti", "u"), ("eti", "a"), ("ity", ""), ("iti", "")):
        if w.endswith(suf) and len(w) > len(suf) + 2:
            base = w[: -len(suf)] + add
            return base[:-1] if suf == "iti" and base.endswith(("nn", "tt")) else base
    return w


@functools.lru_cache(maxsize=None)
def morph(word: str) -> frozenset:
    """Grammatical readings of a commentary word from Vidyut's kosha: ('sup', vibhakti, vacana),
    ('tin', puruṣa, vacana) or ('avy',). A word the kosha does not know (a compound) takes the readings of
    its longest known final part of three letters or more (kṣudrajalāśaye -> āśaye). Sandhi-variable finals
    are restored only when the word as written has no reading (o -> aḥ, r -> ḥ, ṃ -> m)."""
    sp, to, back = _splitter()
    w = norm_word(word)
    if not re.fullmatch(rf"[{IAST_LETTERS}]+", w or "-"):
        return frozenset()

    def readings(f):
        out = set()
        if f.endswith("ḥ"):
            f = f[:-1] + "s"                        # the kosha keys a final visarga as s (devas)
        f = f[:-1] + "m" if f.endswith("ṃ") else f
        for e in _kosha().get(to(f)):
            if getattr(e, "purusha", None) is not None:
                out.add(("tin", str(e.purusha), str(e.vacana)))
            elif getattr(e, "is_avyaya", False) or getattr(getattr(e, "pratipadika_entry", None), "is_avyaya", False):
                out.add(("avy",))
            elif getattr(e, "vibhakti", None) is not None:
                out.add(("sup", str(e.vibhakti), str(e.vacana)))
        return out

    if w in PRONOUN_MORPH or norm_final(w) in PRONOUN_MORPH:
        return frozenset(PRONOUN_MORPH.get(w) or PRONOUN_MORPH[norm_final(w)])
    tags = readings(w)                              # the word as written first: pārtha is a vocative,
    if not tags:                                    # not pārthaḥ with its visarga lost
        for f in _restore(w):
            tags |= readings(f)
    if not tags and len(w) >= 7 and _VERB_END.search(w):
        return frozenset({("tin", "?", "?")})            # tadupapādayati, prakaṭayati: a verb with a prefix
    if not tags:
        for i in range(1, len(w) - 3):
            for f in _restore(w[i:]):
                tags |= {t for t in readings(f) if t[0] == "sup"}
            if tags:
                break
    if not tags:
        nf = norm_final(w)
        nf = nf[:-1] + "m" if nf.endswith("ṃ") else nf
        for end, vib in sorted(_A_STEM_CASES, key=lambda x: -len(x[0])):
            e = end.replace("aṃ", "am")
            if nf.endswith(e) and len(nf) > len(e) + 2:
                tags |= {("sup",) + x for x in vib}
                break
    return frozenset(tags)


_VERB_END = re.compile(r"(?:ayati|ayanti|ayate|yate|yante|āmi|āmaḥ|ayasi|ayāmi)$")
_S = "praTamA dvitIyA tftIyA caturTI paYcamI zazWI saptamI samboDanam".split()
# readings of an unknown word by its ending (a-, ā-, i- and u-stems; the head of a compound the kosha does not
# hold), longest ending first
_A_STEM_CASES = [
    ("ebhyaḥ", [(_S[3], "bahu"), (_S[4], "bahu")]), ("ānām", [(_S[5], "bahu")]), ("āṇām", [(_S[5], "bahu")]),
    ("āyāḥ", [(_S[4], "eka"), (_S[5], "eka")]), ("āyām", [(_S[6], "eka")]), ("āyai", [(_S[3], "eka")]),
    ("ibhiḥ", [(_S[2], "bahu")]), ("ubhiḥ", [(_S[2], "bahu")]), ("īnām", [(_S[5], "bahu")]),
    ("ūnām", [(_S[5], "bahu")]), ("ayā", [(_S[2], "eka")]), ("iṣu", [(_S[6], "bahu")]), ("uṣu", [(_S[6], "bahu")]),
    ("inā", [(_S[2], "eka")]), ("unā", [(_S[2], "eka")]), ("ayaḥ", [(_S[0], "bahu")]), ("avaḥ", [(_S[0], "bahu")]),
    ("iḥ", [(_S[0], "eka")]), ("uḥ", [(_S[0], "eka")]), ("ām", [(_S[1], "eka"), (_S[5], "bahu")]),
    ("im", [(_S[1], "eka")]), ("um", [(_S[1], "eka")]), ("īḥ", [(_S[0], "bahu"), (_S[1], "bahu")]),
    ("asya", [(_S[5], "eka")]), ("ena", [(_S[2], "eka")]), ("eṇa", [(_S[2], "eka")]), ("āya", [(_S[3], "eka")]),
    ("eṣu", [(_S[6], "bahu")]), ("aiḥ", [(_S[2], "bahu")]), ("āni", [(_S[0], "bahu"), (_S[1], "bahu")]),
    ("āṇi", [(_S[0], "bahu"), (_S[1], "bahu")]), ("āt", [(_S[4], "eka")]), ("aḥ", [(_S[0], "eka")]),
    ("āḥ", [(_S[0], "bahu")]), ("ān", [(_S[1], "bahu")]), ("aṃ", [(_S[1], "eka"), (_S[0], "eka")]),
    ("e", [(_S[6], "eka")]), ("ā", [(_S[0], "eka"), (_S[2], "eka")]),
]
# the personal pronouns, whose forms the kosha reads too widely (mayi is only the locative)
PRONOUN_MORPH = {}
for _forms, _vib in (("aham tvam", (_S[0], "eka")), ("mām mā tvām tvā", (_S[1], "eka")), ("mayā tvayā", (_S[2], "eka")),
                     ("mahyam tubhyam", (_S[3], "eka")), ("mat tvat mattaḥ tvattaḥ", (_S[4], "eka")),
                     ("mama tava", (_S[5], "eka")), ("mayi tvayi", (_S[6], "eka")), ("vayam yūyam", (_S[0], "bahu")),
                     ("asmān yuṣmān", (_S[1], "bahu")), ("asmākam yuṣmākam", (_S[5], "bahu"))):
    for _f in _forms.split():
        PRONOUN_MORPH.setdefault(norm_final(_f), set()).add(("sup",) + _vib)
for _f in ("me", "te"):
    PRONOUN_MORPH[_f] = {("sup", _S[3], "eka"), ("sup", _S[5], "eka")}
PRONOUN_MORPH = {k: frozenset(v) for k, v in PRONOUN_MORPH.items()}


@functools.lru_cache(maxsize=None)
def morph_any(word: str) -> frozenset:
    """The readings of every sandhi restoration of a word together (for a verse word: bhāvā = bhāvāḥ)."""
    out = set(morph(word))
    for f in _restore(word):
        out |= morph(f)
    return frozenset(out)


def _agrees(a: frozenset, b: frozenset) -> bool:
    """Same case and number (nominal), or same person and number (verbal)."""
    return bool({t for t in a if t[0] != "avy"} & {t for t in b if t[0] != "avy"})


def _verbal(w: str) -> bool:
    """A finite verb ('bhavati', ''stu', 'syāt tadā' -> syāt): a kosha verb reading, or a common finite form."""
    n = norm_word(w)
    return _FINITE.search(n) is not None or any(t[0] == "tin" for t in morph(n))


def cut_gloss(pratika: str, pada: str, gl: list, text: str, member: str | None = None,
              phrase: bool = False, verse_forms: set | None = None) -> tuple[list, str]:
    """The words of a gloss that are about its word, and how they were cut.

    pratika: the commentary word that names the verse word; pada: the verse word; gl: the gloss words
    [(start, end, word)] in order, as found up to the next verse word; text: the passage text; member: the
    compound member the pratīka names, if any; phrase: the verse word is a pronoun or particle phrase
    ('na tv ahaṃ teṣu'), whose gloss is a paraphrase cut only at the markers. A leading iti is the pratīka's
    own. A whole-word pratīka in an oblique case other than the verse word's (karmaṇā for karmaṇi) does
    not gloss it, unless the gloss is a vigraha or closes with 'ity arthaḥ'; a nominative is the citation
    form and may. When the gloss repeats the verse word (svayaṃ ca … madāśrayaḥ madekādhāraḥ), the cut
    starts after the repetition.
    Returns (kept words, mode) where mode is
    - "closer": the gloss runs to the commentator's 'ity arthaḥ' / 'iti bhāvaḥ' / 'iti yāvat' (cut before it);
    - "iti": cut before a standalone iti (the next pratīka or quotation begins);
    - "vigraha": a relative clause (… yasya saḥ) kept to its correlative and the compound repeated after it;
    - "apposition": words agreeing in case and number (or person and number) with the pratīka, with the
      nominals before a following agreeing word (within three words; four at most in a row), and
      connectives; an absolutive, an indeclinable or a verb that does not agree ends it;
    - "adverbial": 'yathā … tathā' (asaṃśayaṃ yathā syāt tathā), the commentators' idiom for an adverb;
    - "none": no word is about the pratīka (the gloss is dropped).
    A dash, '=', '?' or ';' after the first gloss word ends the gloss (it opens another 'X – Y' pair)."""
    while gl and (norm_word(gl[0][2]) in ("iti", "ity", "he", "ityanena", "anena")):
        gl = gl[1:]                               # 'X iti | …': the pratīka's own iti; 'he' before a vocative
    if not gl:
        return [], "none"
    cut = []
    for k, w in enumerate(gl):
        if k and GLOSS_SEP.search(text[gl[k - 1][1]:w[0]]):
            break
        cut.append(w)
    gl = cut
    words = [norm_word(w[2]) for w in gl]
    # 'X Y ity arthaḥ' / 'X Y iti bhāvaḥ': the commentator's own statement of the meaning
    for k, w in enumerate(words):
        if k and (re.search(r"(?:tyarthaḥ|tibhāvaḥ|tyabhiprāyaḥ|tiyāvat)$", w) or
                  (w in ("iti", "ity") and k + 1 < len(words) and
                   re.match(r"(?:arthaḥ|bhāvaḥ|abhiprāyaḥ|yāvat|āśayaḥ)$", words[k + 1]))):
            fused = re.search(r"(?:tyarthaḥ|tibhāvaḥ|tyabhiprāyaḥ|tiyāvat)$", w)
            return (gl[:k + 1] if fused else gl[:k]), "closer"
    iti = next((k for k, w in enumerate(words) if w in ("iti", "ity")), None)
    if iti is not None:
        gl, words = gl[:iti], words[:iti]
        if not gl:
            return [], "none"
    if phrase:
        return gl[:8], "phrase"
    key = _letters(pada)[:max(4, len(_letters(pada)) - 2)]
    rep = [k for k, w in enumerate(words[:-1]) if k and len(key) >= 4 and _letters(w).startswith(key)]
    if rep:                                       # the verse word repeated: its gloss follows the repetition
        r = rep[-1]
        pratika, gl, words = gl[r][2], gl[r + 1:], words[r + 1:]
    rel = next((k for k, w in enumerate(words[:6]) if w in RELATIVE or w in RELATIVE_NOM), None)
    if rel is not None:
        cor = next((k for k in range(rel + 1, min(len(words), rel + 8)) if words[k] in CORRELATIVE), None)
        if cor is None and words[rel] in RELATIVE_NOM:
            rel = None                            # 'yad uktam …': a clause, not a vigraha
    if rel is not None:
        end = cor + 1 if cor is not None else rel + 1
        if end < len(words) and (words[end] == norm_word(pada) or _sim(words[end], norm_word(pada)) > 0.8):
            end += 1
        return gl[:end], "vigraha"
    sah = next((k for k, w in enumerate(words[:5]) if re.match(r"(?:sahit|yukt|saṃyukt|viśiṣṭ|rahit|varjit)", w)
                or w == "saha"), None)
    if sah is not None and any(w in ("tena", "tayā", "taiḥ", "tābhyāṃ") or w.endswith(("ena", "eṇa", "ayā", "aiḥ"))
                               for w in words[:sah]):
        return gl[:sah + 1], "vigraha"            # 'tena vijñānena sahitam': the vigraha of a sa- compound
    if words and words[0] in ("yathā", "yena") and \
            (t := next((k for k, w in enumerate(words[:6]) if k and ("tathā" in w or w.startswith(("tena", "evam", "evaṃ")))),
                       None)):
        return gl[:t + 1], "adverbial"            # 'asaṃśayaṃ yathā syāt tathā': the commentators' adverb idiom
    v = morph_any(pada)                         # a verse word in sandhi (bhāvā before r) may be any of its forms
    sp = _strip_iti(pratika)
    p = morph(sp) or v
    if sp.endswith(("a", "ā")) and norm_word(gl[0][2])[:1] in tuple("āiīuūeo"):
        p = p | morph(sp + "ḥ")                   # gatavyatha ādhiśūnyaḥ: the visarga lost before a vowel
    if member is None and p and v and any(t[0] == "sup" for t in v) and any(t[0] == "sup" for t in p) \
            and not _agrees(p, v) and \
            not all(t[1] in ("praTamA", "samboDanam") for t in p if t[0] == "sup"):
        return [], "none"         # another case of the word (karmaṇā for karmaṇi): not a gloss of this one
    if member is None and len(_letters(sp)) > len(_letters(pada)) + 4 and _sim(sp, pada) < 0.75 and \
            _letters(sp)[:3] == _letters(pada)[:3] and \
            not any(len(f) >= 4 and _letters(sp).endswith(_letters(f)[:-1]) for f in (verse_forms or ())):
        return [], "none"         # the pratīka is a compound the word begins (māyāniyantāram for māyā), not
                                  # the verse's own words joined (sāttvikabhāvāḥ for sāttvikā bhāvāḥ)
    if not p or all(t[0] == "avy" for t in p):
        # an indeclinable, absolutive or unknown pratīka: glossed by an indeclinable or adverb (tataḥ ->
        # tasmāt), or by a phrase that ends in an absolutive (dṛṣṭvā -> … sākṣātkṛtya)
        absol = next((k for k, w in enumerate(words[:6]) if re.search(r"(?:tvā|ya|tya)$", w) and
                      any(t[0] == "avy" for t in morph(w))), None)
        if absol is not None and re.search(r"(?:tvā|ya)$", _strip_iti(pratika)):
            return gl[:absol + 1], "apposition"
        keep = []
        for k, w in enumerate(words[:4]):
            m = morph(w)
            if _verbal(w) or (m and not any(t[0] == "avy" for t in m) and
                              not re.search(r"(?:tayā|tvāt|tvena|taḥ|vat|am|aṃ)$", w)):
                break
            keep.append(gl[k])
        return (keep, "apposition") if keep else ([], "none")
    verb = any(t[0] == "tin" for t in p)
    pend = _strip_iti(pratika)[-1:]

    def agrees(w):
        shared = {t for t in morph(w) if t[0] != "avy"} & {t for t in p if t[0] != "avy"}
        if shared and all(t[1] == "samboDanam" for t in shared):
            return w[-1:] == pend          # a vocative glosses a vocative of the same stem class (anagha niṣpāpa)
        return bool(shared)

    keep, last = [], -1
    for k, w in enumerate(words):
        if w in CONNECTIVE:
            continue
        if agrees(w) and (verb or not _verbal(w)):
            last = k
            continue
        m = morph(w)
        dependent = (not m or all(t[0] == "sup" for t in m)) and k - last <= 5 and not _verbal(w)
        if dependent and any(agrees(x) and (verb or not _verbal(x)) for x in words[k + 1:k + 5]):
            continue          # a nominal before its head within three words (maddāsya…ekatamena bhāvena … gataḥ)
        break
    if last < 0:
        return [], "none"
    return gl[:last + 1], ("iti" if iti is not None else "apposition")


# ------------------------------------------------------------------------------------------- glosses
CLAUSE_END = re.compile(r"\|\||\||//|/|॥|।")


def _clauses(text: str) -> list[tuple[int, int]]:
    """Clause spans, cut at daṇḍas and '/' outside [cite …]."""
    spans, pos = [], 0
    protected = [(m.start(), m.end()) for m in re.finditer(r"\[cite [^\]]*\]", text)]
    for m in CLAUSE_END.finditer(text):
        if any(a <= m.start() < b for a, b in protected):
            continue
        if m.start() > pos:
            spans.append((pos, m.start()))
        pos = m.end()
    if pos < len(text):
        spans.append((pos, len(text)))
    return [(a, b) for a, b in spans if text[a:b].strip()]


def _kind(text: str, context: str) -> tuple[str, str | None]:
    """Kind of a gloss: a dispute when the gloss or its clause context argues against a reading; otherwise
    derivation, vigraha, construal or sense by the gloss's own words."""
    blob = text + " " + context
    for rx, _ in DISPUTE:
        if re.search(rx, blob):
            against = "unnamed"
            for rx2, who in AGAINST:
                if re.search(rx2, blob):
                    against = who
                    break
            return "dispute", against
    if DERIVATION.search(text):
        return "derivation", None
    if VIGRAHA.search(text) or re.search(r"\bca\b.*\bca\b", text):
        return "vigraha", None
    if CONSTRUAL.search(text):
        return "construal", None
    return "sense", None


def _content(words: list[str], verse_forms: set[str]) -> bool:
    """Some word of the gloss is neither a stop word, a conjunction (GLUE), a word of the verse, a citation,
    a pronoun nor a finite verb: a gloss that is only 'bhavati', ''stu', 'syāt tadā', 'hi yasmāt' or 'eveti'
    (iti stripped) says nothing about its word."""
    for w in words:
        n = norm_word(w)
        n = "a" + n[1:] if w.startswith("'") else n
        b = _strip_iti(n) if len(n) > 4 else n
        if n and n not in STOP and b not in STOP and n not in GLUE and b not in GLUE and \
                norm_final(n) not in verse_forms and not n.startswith("[") and len(n) > 1 \
                and n not in _PRON_F and norm_final(n) not in _PRON_F and not _verbal(n):
            return True
    return False


# conjunctions, interrogatives and the copula that hold a sentence together but gloss nothing
GLUE = {"yasmāt", "yasmād", "tasmāt", "tasmād", "yataḥ", "yato", "ataḥ", "ato", "ata", "ityata", "ityataḥ", "tataḥ",
        "tato", "kīdṛśam", "kīdṛśaṃ", "kīdṛśaḥ", "kīdṛśī", "katham", "kathaṃ", "kim", "kiṃ", "kutaḥ", "kuta", "asi", "si",
        "asmi", "smi", "ca", "cāpi", "cāpy", "caiva", "eva", "ev", "api", "apy", "hi", "tu", "vā", "na", "yadi", "tarhi",
        "yathā", "tathā", "iva", "tadā", "yadā", "atha", "athavā", "punaḥ", "punar", "sati", "śeṣaḥ", "jātaḥ", "jāto"}


MAX_GLOSS_WORDS = 30


WORD_TOKEN = re.compile(r"\[cite [^\]]*\]|[^\s|/–,;:!?()\"‘’“”]+")
_AHA = re.compile(r"(?:āha|āhuḥ|ucyate|vyācaṣṭe|vivṛṇoti|darśayati|spaṣṭayati|sphuṭayati|kathayati|dyotayati)$")
_CLOSER = re.compile(r"(?:ity|iti)\s*(?:arthaḥ|bhāvaḥ|abhiprāyaḥ|yāvat)\s*$|(?:tyarthaḥ|tibhāvaḥ|tyabhiprāyaḥ)\s*$")


def _is_iti(w: str) -> bool:
    return norm_word(w) in ("iti", "ity")


def passage_glosses(p: Passage, pi: int, units: list[Unit], matcher: Matcher, verse_forms: set[str]) -> list[dict]:
    """Word glosses of one passage.

    1. Every word of every clause (cut at daṇḍas outside citations) gets its candidate units (Matcher).
    2. Each word takes one unit: a unit named by two or more other words of the clause (a vigraha) wins,
       then the unit with more support in this and the neighbouring clauses, then the better reading.
       A compound member named alone needs context: the same unit nearby, another verse word in the clause,
       a pratīka or śabda form, or the head of its clause.
    3. Pronoun units count only as a pratīka, beside another verse word, or as part of a quoted phrase
       ('na tv ahaṃ teṣu'); a phrase is recorded on its last verse word with all its tokens.
    4. A hit's gloss runs to the next hit of another unit (a pronoun cuts it only as the next word of the
       verse), and the commentarial patterns are applied:
       - 'X iti |', a clause holding only X, or X closing a clause before '… ity arthaḥ |': the next clause;
       - '… āha X iti' (a sub-commentary's pratīka): the lead-in up to 'āha' (or the previous clause when the
         lead-in is only 'ity ata āha') with what follows;
       - '… ityādayaḥ X': the list before X;
       - a fused word (vibhāvasur atrāgniḥ written as one) with nothing after it: the word itself;
       - 'X Y iti …' and a clause opening 'X Y …' in verse order: the gloss belongs to each;
       - a gloss that is only a particle ('kaścid eva'), a verb ('bhavati') or a conjunction is dropped.
    5. A gloss that only introduces the next pratīka ('… ity āśaṅkyāha Y iti') is dropped; a record needs a
       content word, unless it is a dispute. A clause with no hit that argues against a reading is a dispute
       on the unit glossed in the clause before it."""
    text = p.text
    out = []
    clauses = _clauses(text)
    words_all = [(m.start(), m.end(), m.group(0)) for m in WORD_TOKEN.finditer(text)]
    cwords = [[w for w in words_all if ca <= w[0] < cb] for ca, cb in clauses]
    nw = lambda w: norm_word(w[2])                                    # noqa: E731

    # 1. candidates
    cands = []
    for words in cwords:
        row = []
        for j, w in enumerate(words):
            hs = []
            if not w[2].startswith("["):
                adverbial = nw(w) == "yathā" and j + 1 < len(words) and re.match(r"bhava|syāt", nw(words[j + 1]))
                formula = norm_final(w[2]) in _FORMULA_F and j > 0 and nw(words[j - 1]) in FORMULA_PREV
                if not adverbial and not formula:
                    hs = matcher.match_all(w[2])
            row.append(hs)
        cands.append(row)

    def support(ci: int, j: int, unit: int, key=None) -> int:
        """Other words of this and the neighbouring clauses naming the unit by another key (whole or member)."""
        return sum(1 for cj in range(max(0, ci - 1), min(len(cands), ci + 2))
                   for jj, hs in enumerate(cands[cj]) if (cj, jj) != (ci, j)
                   and any(h.unit == unit and (h.member != key or key is None) for h in hs))

    # 2-3. choose a unit per word; filter members and pronouns; join quoted phrases
    chits, also = [], {}
    for ci, words in enumerate(cwords):
        hits = []
        for j, hs0 in enumerate(cands[ci]):
            hs = [h for h in hs0 if h.how != "also"]
            if not hs:
                continue
            keys = {}
            for jj, hh in enumerate(cands[ci]):
                if jj != j:
                    for h in hh:
                        keys.setdefault(h.unit, set()).add(h.member or "")
            def near(h, ci=ci, j=j):
                """Other words of the clause naming the same or a neighbouring verse word (±3 tokens)."""
                t, n = units[h.unit].token, 0
                for jj, hh in enumerate(cands[ci]):
                    toks = {units[x.unit].token for x in hh}
                    if jj != j and toks:
                        n += 2 if t in toks else (1 if min(abs(t - x) for x in toks) <= 3 else 0)
                return n

            h = max(hs, key=lambda h: (len(hs) > 1 and len(keys.get(h.unit, ())) >= 2, -Matcher.RANK[h.how],
                                       near(h), support(ci, j, h.unit, h.member)))
            also[(ci, j)] = [h2 for h2 in hs0 if h2.how == "also" and h2.unit != h.unit]
            if h.how in ("member", "inside", "vidyut") and h.member is not None:
                others = {x[0].unit for jj, x in enumerate(cands[ci]) if jj != j and x} - {h.unit}
                others = {x for x in others if units[x].kind == "content"}
                marked = h.pratika or (j + 1 < len(words) and _is_iti(words[j + 1][2])) or \
                    re.search(r"(?:śabd|pad|kār)", nw(words[j])[max(len(h.member) - 1, 0):])
                first = not any(cands[ci][jj] for jj in range(j)) and j <= 2
                head = j <= 3 and h.how == "member" and not _continues(nw(words[j]), h.member)
                # the paraphrase context suffices only for a compound's sole content member (sa-vijñāna,
                # mad-āśraya); a member of a compound of content words (jīva-bhūta) needs its compound nearby
                labels = {re.sub(r"[mḥ]$", "", x) for x in units[h.unit].stems.values() if x}
                sole = len(labels) <= 1
                if not (support(ci, j, h.unit, h.member) or marked or first or
                        (sole and (len(others) >= 2 or (others and head)))):
                    continue
            hits.append((j, h))
        keep = [(j, h) for j, h in hits if h.how != "pronoun" or h.pratika
                or (j + 1 < len(words) and _is_iti(words[j + 1][2]))
                or any(abs(j2 - j) <= 3 and h2.unit != h.unit for j2, h2 in hits)]
        merged, q = [], 0
        while q < len(keep):
            r = q
            while r + 1 < len(keep) and keep[r + 1][0] == keep[r][0] + 1 and \
                    units[keep[q][1].unit].kind != "content" and units[keep[r + 1][1].unit].kind != "content" and \
                    abs(units[keep[r + 1][1].unit].token - units[keep[q][1].unit].token) <= 4:
                r += 1
            if r > q:
                run = keep[q:r + 1]
                last = max(run, key=lambda x: units[x[1].unit].token)
                ph = Hit(last[1].unit, None, "phrase", any(x[1].pratika for x in run))
                ph.run = sorted({units[x[1].unit].token for x in run})
                merged.append((run[0][0], ph))
                merged += [(x[0], Hit(last[1].unit, None, "phrase-part", x[1].pratika)) for x in run[1:]]
            else:
                merged.append(keep[q])
            q = r + 1
        chits.append(merged)

    def next_clause(ci: int, unit: int) -> list:
        if ci + 1 >= len(clauses):
            return []
        cut = next((j2 for j2, h2 in chits[ci + 1] if h2.unit != unit), len(cwords[ci + 1]))
        return cwords[ci + 1][:cut][:MAX_GLOSS_WORDS]

    # 4-5. segments and records
    last_unit, last_ci = None, -2
    for ci, (ca, cb) in enumerate(clauses):
        words, hits = cwords[ci], chits[ci]
        if not hits:
            kind, against = _kind(text[ca:cb], "")
            named_before = [h.unit for cj in (ci - 2, ci - 1) if cj >= 0 for hs in cands[cj] for h in hs[:1]
                            if units[h.unit].kind == "content"]
            target = last_unit if last_ci == ci - 1 else (named_before[-1] if named_before else None)
            if kind == "dispute" and target is not None:
                out.append(_rec(units[target], None, p, pi, "", text[ca:cb].strip(), kind, against, ca, cb))
            continue
        k, prev_end, pending = 0, -1, []
        while k < len(hits):
            j, h = hits[k]
            if h.how == "phrase-part":
                k += 1
                continue
            u = units[h.unit]
            members, m, jlast, prat_part = {h.member}, k + 1, j, False
            while m < len(hits):
                j2, h2 = hits[m]
                if h2.how == "phrase-part" or h2.unit == h.unit:
                    if h2.how == "phrase-part":
                        jlast, prat_part = j2, prat_part or h2.pratika
                    else:
                        members.add(h2.member)
                    m += 1
                    continue
                d = units[h2.unit].token - u.token
                glossed = any(not _is_iti(w[2]) for w in words[jlast + 1:j2])
                if units[h2.unit].kind != "content" and not h2.pratika and h2.how != "phrase" and \
                        not (d == 1 or (d in (2, 3) and glossed)):
                    m += 1                                    # a pronoun inside this gloss
                    continue
                break
            end_j = hits[m][0] if m < len(hits) else len(words)
            gl = words[jlast + 1:end_j]
            prat = h.pratika or prat_part or bool(gl and _is_iti(gl[0][2]))
            aha_before = j > 0 and _AHA.search(nw(words[j - 1])) is not None
            if not prat and end_j == len(words) and not [w for w in gl if not _is_iti(w[2])] and aha_before:
                prat = True                                   # '… ity āha X |' quotes X
            lead = []
            if prat and aha_before:
                lead = words[prev_end + 1:j]
                if not _content([w[2] for w in lead[:-1]], verse_forms):
                    lead = (cwords[ci - 1][-MAX_GLOSS_WORDS:] if ci else []) + lead
                lead = lead[-MAX_GLOSS_WORDS:]
            before = []
            j0 = j
            while j0 > 0 and cands[ci][j0 - 1]:
                j0 -= 1                                       # back over adjacent verse words ('sāttvikā bhāvāḥ')
            if not [w for w in gl if not _is_iti(w[2])] and j0 > 0 and \
                    re.search(r"(?:ādayaḥ|ādayo|ādayas|ādi)$", nw(words[j0 - 1])):
                b0 = max([jj + 1 for jj, _h in hits if jj < j0] + [0])
                before = words[b0:j0]                         # '… ityādayaḥ X': the list before X
            if not [w for w in gl if not _is_iti(w[2])] and m >= len(hits):
                alone = len([w for w in words if not _is_iti(w[2])]) == 1
                closer = ci + 1 < len(clauses) and _CLOSER.search(text[clauses[ci + 1][0]:clauses[ci + 1][1]])
                if prat or alone or closer:
                    gl = gl + next_clause(ci, h.unit)
            gl = gl[:MAX_GLOSS_WORDS]
            gl_raw = gl
            cut_mode = None
            if gl and not before:
                mm0 = {x for x in members if x}
                ctx0 = text[ca:cb]
                if ci and re.search(r"\bsati\b|\bsyāt\b", ctx0):
                    ctx0 += " " + text[clauses[ci - 1][0]:clauses[ci - 1][1]]
                kind0, _ag = _kind(words[j][2] + " " + text[gl[0][0]:gl[-1][1]], ctx0)
                # a statement about the word (a dispute, its derivation, its construal) is cut only at the
                # markers; a sense must be about the word by case agreement, vigraha or 'ity arthaḥ'
                gl, cut_mode = cut_gloss(words[j][2], u.pada, gl, text,
                                         member=(min(mm0) if mm0 else (h.member or None)),
                                         phrase=(u.kind != "content" or h.how in ("phrase", "pronoun")
                                                 or kind0 == "dispute"
                                                 or (kind0 in ("derivation", "construal") and
                                                     _CITED.search(nw(words[j])) is not None)),
                                         verse_forms=verse_forms)
                if not gl and not lead:
                    gl_raw = []
            gl_words = [w[2] for w in lead + before + gl]
            # the adverb idiom (yathā syāt tathā), or a paraphrase of a phrase unit ('na tv ahaṃ teṣu' -> 'na
            # varte'), may be verbs and particles; a single pronoun's 'gloss' of that kind (te -> 'syāt tadā') not
            idiom = bool(gl) and not before and any(norm_word(w[2]) not in STOP for w in gl) and \
                (cut_mode == "adverbial" or (cut_mode == "phrase" and (len(u.tokens) > 1 or h.how == "phrase")))
            fused = False
            if not _content(gl_words, verse_forms):
                wd = nw(words[j])
                fs = sorted(f for f in u.forms | u.pforms | set(u.stems) if len(f) >= 3 and wd.startswith(f[:-1]))
                if fs:
                    f = max(fs, key=len)
                    rests = [wd[len(f) - 1:], wd[len(f):], wd[len(f) + 1:]]
                    tail_named = any(len(r) >= 3 and matcher.match_all(r) for r in rests)
                    if len(wd) >= len(f) + 5 and not tail_named and _fused_gloss(wd, f, u.pada, verse_forms):
                        fused = True                          # the word carries its own gloss
            pieces = [text[x[0][0]:x[-1][1]] for x in (lead, before) if x]
            gl_text = " … ".join(pieces + ([text[gl[0][0]:gl[-1][1]]] if gl else []))
            if fused and not gl_text:
                gl_text = words[j][2]
            start = min([words[j][0]] + [w[0] for w in lead + before])
            end = max([words[j][1]] + [w[1] for w in gl])
            ctx = text[ca:cb]
            if ci and re.search(r"\bsati\b|\bsyāt\b", ctx):
                ctx += " " + text[clauses[ci - 1][0]:clauses[ci - 1][1]]
            kind, against = _kind(words[j][2] + " " + gl_text, ctx)
            aha_at = [q for q, w in enumerate(gl_raw) if _AHA.search(nw(w))]
            lead_in = bool(aha_at) and (
                (m < len(hits) and aha_at[-1] == len(gl_raw) - 1 and
                 (hits[m][1].pratika or (hits[m][0] + 1 < len(words) and _is_iti(words[hits[m][0] + 1][2]))))
                or (len(gl_raw) - aha_at[-1] <= 2 and aha_at[-1] < len(gl_raw) - 1 and
                    re.search(r"(?:iti|eti|īti|ity)$", nw(gl_raw[-1]))))
            ok = (_content(gl_words, verse_forms) or fused or idiom) and not (lead_in and not lead)
            mm = {x for x in members if x}
            member = mm.pop() if len(mm) == 1 and None not in members else None
            if (ok or kind == "dispute") and gl_text.strip():
                rec = _rec(u, member, p, pi, words[j][2], gl_text.strip(), kind, against, start, end)
                if getattr(h, "run", None):
                    rec["tokens"] = h.run
                out.append(rec)
                for h2 in also.get((ci, j), []):
                    out.append(_rec(units[h2.unit], None, p, pi, words[j][2], rec["gloss"], kind, against, start, end))
                # 'X Y iti …' and a clause opening 'X Y …' (verse order): the gloss belongs to X as well
                share = prat or kind == "dispute" or (pending and pending[0][0] <= 1 and
                                 all(units[a.unit].token < units[b.unit].token
                                     for (_x, a), (_y, b) in zip(pending, pending[1:] + [(j, h)])))
                if share:
                    for (pj, ph) in pending:
                        g2 = rec["gloss"]
                        if kind != "dispute" and gl:          # the shared words must be about this word too
                            kept, _mode = cut_gloss(words[pj][2], units[ph.unit].pada, gl, text)
                            if not kept or not _content([w[2] for w in kept], verse_forms):
                                continue
                            g2 = text[kept[0][0]:kept[-1][1]]
                        out.append(_rec(units[ph.unit], ph.member, p, pi, words[pj][2], g2, kind, against,
                                        words[pj][0], end))
                pending = []
            elif not gl and m < len(hits) and hits[m][0] == jlast + 1 and units[h.unit].kind == "content":
                pending.append((j, h))                        # adjacent to the next verse word: wait for its gloss
            else:
                pending = []
            last_unit, last_ci = h.unit, ci
            prev_end = max(jlast, (end_j - 1) if m < len(hits) else len(words) - 1)
            k = m
    return out


def _rec(u: Unit, member, p: Passage, pi: int, pratika: str, gloss: str, kind: str, against, start: int, end: int):
    r = {"token": u.token, "pada": u.pada, "member": member, "work": p.work, "pratika": pratika, "gloss": gloss,
         "kind": kind, "locus": p.locus_at(start), "passage": pi, "span": [start, end]}
    if len(u.tokens) > 1:
        r["tokens"] = u.tokens
    if against:
        r["against"] = against
    return r


KIND_ORDER = {"sense": 0, "vigraha": 1, "derivation": 2, "construal": 3, "dispute": 4}


# ------------------------------------------------------------------------------------------- record
def build_record(ref: str) -> dict:
    c, v = parse_locus(ref)
    lib = library()
    padas, units = verse_units(ref)
    verse_forms = {f for u in units for f in u.forms | u.pforms | u.particles}
    matcher = Matcher(units)
    idxs = sorted(lib.by_verse[ref], key=lambda i: (list(WORKS).index(lib.passages[i].work), i))
    passages = [lib.passages[i] for i in idxs]
    glosses = []
    for pi, p in enumerate(passages):
        glosses += passage_glosses(p, pi, units, matcher, verse_forms)
    seen, uniq = set(), []
    for g in glosses:
        key = (g["token"], g["work"], re.sub(r"\s+", " ", norm_word(g["gloss"])), g["kind"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(g)
    order = list(WORKS)
    uniq.sort(key=lambda g: (g["token"], KIND_ORDER[g["kind"]], order.index(g["work"]), g["span"][0]))
    works = {}
    present = {p.work for p in passages}
    nc = [x for x in lib.no_comment if x["verse"] == ref]
    for wid, w in WORKS.items():
        if wid == "yamuna.gas":
            works[wid] = {**_wmeta(w), "status": "chapter-level", "copies": [{"src": "VT/" + VT_FILES["yamuna"],
                                                                               "role": "primary"}]}
            continue
        copies = []
        for p in passages:
            if p.work == wid:
                copies.append({"src": p.src, "locus": p.locus, "script": p.script, "role": p.copy})
                if p.gg_ids and p.src != "GG":
                    copies.append({"src": "GG", "locus": "GG#" + ",".join(map(str, p.gg_ids)), "script": "deva",
                                   "role": "collated"})
        status = "present" if wid in present else ("no_comment" if any(x["work"] == wid for x in nc) else "missing")
        works[wid] = {**_wmeta(w), "status": status, "copies": copies}
    yam = lib.yamuna.get(c)
    rec = {
        "schema": SCHEMA, "verse": ref,
        "text": " / ".join(bori_hemistichs().get(ref, [])),
        "tokens": [{"i": p["i"], "pada": p["pada"]} for p in padas],
        "works": works,
        "passages": [{"work": p.work, "covers": p.covers, "avatarana": p.avatarana, "text": p.text,
                      "members_at": p.members_at, "variants": p.variants, "locus": p.locus, "copy": p.copy,
                      "notes": p.notes} for p in passages],
        "word_glosses": uniq,
        "chapter_context": [yam] if yam else [],
        "no_comment": [{"work": x["work"], "reason": x["reason"], "locus": x["locus"]} for x in nc],
        "quoted_in": _quotations().get(ref, {}),
        "sources": {"VT": str(VT_DIR), "GG": str(GG_FILE)},
    }
    return rec


def _wmeta(w: dict) -> dict:
    return {k: w.get(k) for k in ("author", "work", "comments_on", "tradition")}


@functools.lru_cache(maxsize=1)
def _quotations() -> dict[str, dict]:
    f = OUT_DIR / "gita_quotations.json"
    if not f.exists():
        return {}
    d = json.loads(f.read_text(encoding="utf-8"))
    out: dict[str, dict] = {}
    for path, verses in d.items():
        for ref, lines in verses.items():
            out.setdefault(ref, {})[path] = lines
    return out


def verse_witnesses(locus: str) -> dict:
    """See the module docstring."""
    c, v = parse_locus(locus)
    ref = vref(c, v)
    f = OUT_DIR / f"{ref}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    return build_record(ref)


# ------------------------------------------------------------------------------------------- word alignment
def _letters(s: str) -> str:
    return re.sub(rf"[^{IAST_LETTERS}]", "", norm_word("a" + s[1:] if s.startswith("'") else s))


def _names(pratika: str, keys: list[str]) -> bool:
    """The pratīka (its iti removed) begins with, or as a compound contains, one of the word's keys."""
    p = _letters(_strip_iti(pratika))
    p = p[2:] if p.startswith("he") and len(p) > 5 else p
    return any(p.startswith(k) or (len(k) >= 5 and k in p) for k in keys)


def glosses_for_word(locus: str, form: str, stem: str | None = None, members=None, occurrence: int | None = None,
                     record: dict | None = None, token: int | None = None) -> list[dict]:
    """The word glosses of one verse word, aligned by the word itself, never by token index.

    Input: a BORI locus "C.V"; `form`: the verse word as another layer writes it (the grammar layer splits
    sandhi differently: 'mayā', 'anagha' where the commentary record has one token 'mayānagha'); `stem`
    and `members`: its stem and compound members, if known; `occurrence`: which occurrence of the form in
    the verse (0 = first; None = the first, marked ambiguous when the form occurs in more than one token);
    `record`: the verse's witness record (read when None); `token`: the BORI token known to hold the word
    (the grammar record's `bori_token`), which replaces the search by form.
    Output: the record's word_glosses that belong to this word, each with `aligned_by` and `alignment`
    ("exact" when the token is this word alone, "by_pratika" when the pratīka picks this word out of a
    token of several words, "ambiguous" when the occurrence was not given and the form occurs in more than
    one token). An occurrence or token that does not exist returns one record
    {"alignment": "misaligned", "form", "occurrence", "tokens"} instead of a neighbouring token's glosses;
    callers keep only rows whose alignment is not "misaligned".
    - "token": the commentary token is this word alone (its letters equal the form's, sandhi aside, and the
      stem, when given, begins it: given form 'mayānagha' and stem 'anagha', the token holds two words);
    - "pratika": the token holds this word with others, and the gloss's pratīka names this word (begins
      with its stem or form, or contains a compound member of five letters or more), or its `member` is
      one of the word's members.
    A gloss of another word in the same token is left out; a word that no token holds has no glosses.
    Failure: ValueError for a malformed locus or an empty form."""
    if not form or not form.strip():
        raise ValueError("form must be a non-empty IAST word")
    rec = record or verse_witnesses(locus)
    f = _letters(form)
    restored = {_letters(x) for x in _restore(form)} | {f}
    core = f[:-1] if len(f) > 3 else f                  # the last letter changes in sandhi
    # vowel length folded: a word whose first vowel merged with the last of the word before (mayā + anagha
    # written mayānagha) is found inside the token
    cands = [t for t in rec["tokens"] if core and _fold(core) in _fold(_letters(t["pada"]))]
    if token is not None:
        tok = next((t for t in rec["tokens"] if t["i"] == token), None)
        if tok is None:
            return [{"alignment": "misaligned", "form": form, "occurrence": occurrence, "tokens": [token]}]
        cands = [tok]
    elif not cands:
        return []
    elif occurrence is not None and not 0 <= occurrence < len(cands):
        return [{"alignment": "misaligned", "form": form, "occurrence": occurrence,
                 "tokens": [t["i"] for t in cands]}]
    else:
        tok = cands[occurrence or 0]
    exact_tokens = [t for t in rec["tokens"] if _letters(t["pada"]) == f or
                    bool({_letters(x) for x in _restore(t["pada"])} & restored)]
    ambiguous = occurrence is None and token is None and len(exact_tokens) > 1
    whole = bool({_letters(x) for x in _restore(tok["pada"])} & restored) or _letters(tok["pada"]) == f
    if whole and stem and len(_letters(stem)) >= 3 and \
            not _fold(_letters(tok["pada"])).startswith(_fold(_letters(stem))[:3]):
        whole = False             # the form is the whole token but the stem starts inside it (mayānagha, anagha)
    keys = [k for k in {_letters(stem or "")[:-1] if stem and len(stem) > 3 else _letters(stem or ""),
                        core, *[_letters(m) for m in (members or []) if len(m) >= 3]} if len(k) >= 2]
    mem = set(members or []) | ({stem} if stem else set())
    out = []
    for g in rec["word_glosses"]:
        toks = set(g.get("tokens") or []) | {g["token"]}
        if tok["i"] not in toks:
            continue
        if whole:
            out.append({**g, "aligned_by": "token", "alignment": "ambiguous" if ambiguous else "exact"})
        elif (g.get("member") and g["member"] in mem) or _names(g["pratika"], keys):
            out.append({**g, "aligned_by": "pratika", "alignment": "ambiguous" if ambiguous else "by_pratika"})
    return out


# ------------------------------------------------------------------------------------------- witness selection (M4)
# What a scholar reads a commentary for, selected per grammar word for the witness stage (M4) and the word
# studies only; nothing before the witness stage may read it. Joined to the word by its form, case and
# number and by the commentator's pratīka, never by index. See witnesses_for_word.
GRAMMAR_DIR = ROOT / "internal/gita_pipeline/sources/grammar/verses"
_VIB = {"prathamā": "praTamA", "dvitīyā": "dvitIyA", "tṛtīyā": "tftIyA", "caturthī": "caturTI",
        "pañcamī": "paYcamI", "ṣaṣṭhī": "zazWI", "saptamī": "saptamI", "sambodhana": "samboDanam"}
_VAC = {"ekavacana": "eka", "dvivacana": "dvi", "bahuvacana": "bahu"}
_TAIL = ("eva", "api", "ca", "tu", "hi", "vā")
_PARTICIPLE = {"śatṛ", "śānac", "kta", "ktavatu", "cānaś", "kānac", "kvasu"}
# a gloss word that opens, introduces or comments on the commentary rather than saying what the word means
_LEADIN = re.compile(r"(?:āha|āhuḥ)$|āśa[ṃṅ]k|^ity?ata|ityāha|pradarśya|vyācaṣṭe|sphuṭayati|vyākaroti|upavarṇya|"
                     r"avatārayati|ityādinā|prapañcayati|darśayati|kathayati|viśadayan|^(?:apara|anye|kecit|"
                     r"aparastu|kecittu|anyetu)")
_META = re.compile(r"^(?:vākya|sa[ṃm]ba[ṃn]dh|anvay|adhyāhār|kriyāviśeṣaṇ|viśeṣaṇ|viv[ai]kṣ|prakṛt[aā]|"
                   r"śeṣa[ḥsṃm]?$|śloka|pad(?:ābhyāṃ|ābhyām|asya|ena|am|aṃ)$|vyākhyā|pakṣa|ity|iti[a-zāīū])|"
                   r"(?:artha[ḥs]?|artho|bhāva[ḥs]|bhāvo|abhiprāya[ḥs]?|virodha[ḥs]?|(?<!pr)(?<=[a-zāīūṛṃḥ])okta[mṃ])$")
_INNER_ITI = re.compile(rf"(?<![nd])[ie]ty[aāuūeo][{IAST_LETTERS}]")
_PERSONAL = {norm_final(x) for x in ("aham", "tvam", "vayam", "yūyam")}
_SARVA = re.compile(r"^sarv(?:aḥ|o|am|aṃ|e|eṣāṃ|eṣām|asya|ena|asmin|aiḥ|ān|āṇi|āni|ā|āḥ|asmai|asmāt|eṣu|aś|aṃ)$")
_CLOSER_END = re.compile(r"(?:ity|iti|t)\s*(?:arthaḥ|bhāvaḥ|abhiprāyaḥ)$")
_ADVERB_IDIOM = re.compile(r"^yathā (?:syāt|syāttathā|bhavati|bhavaty|bhavet)\s*(?:tathā|evam|evaṃ)?$")
# statements: construal (which word goes with which, kriyāviśeṣaṇa or adjective, adhyāhāra), derivation
# (the word's affix, root, prefix or the word as a word), dispute (another reading named and argued)
_ST_CONSTRUAL = re.compile(r"kriyāviśeṣaṇ|viśeṣaṇ(?:am|aṃ|atvena|atvam|atvaṃ)\b|samānādhikaraṇ|vaiyadhikaraṇ|"
                           r"adhyāhār|anvay|(?:iti|ity|anena|ityanena|ena)\s*(?:saṃ|sam)bandh|sambandhitvena|"
                           r"saṃbandhitvena|\biti śeṣaḥ|tiśeṣaḥ|anuṣaṅg|anuṣajya|anukṛṣ|vākyadvay|vākyabhed|"
                           r"kriyāpad|kartṛvācak|karmavācak|karmaṇi prayog|kartari prayog|[ti]itivat\b")
_ST_DERIVATION = re.compile(r"śabd(?:aḥ|o|asya|ena|ayoḥ|au|ena)|upasarg|pratyay|\bdhātu|śat[rṛ](?!u)|śānac|vyutpatti|"
                            r"nirukt|\bpadasya\b|itipadasya|yaugik|rūḍhi|\bāṅ\b|āṅo")
_ST_DISPUTE = re.compile(r"apākartu[mṃ]|nirāsārtha[mṃ]|nirasta[mṃ]|nirākṛta[mṃ]|pratyukta[mṃ]|parāsta[mṃ]|"
                         r"(?:\b|(?<=[dtn]))ayukt(?:am|aṃ|ā|aḥ)\b|\bna yukta[mṃ]|anupapanna[mṃ]|\basaṃgata[mṃ]|nirarthak|"
                         r"\biti kecit|\bity eke\b|\bkecit tu\b|kecittu|\bkecid āhuḥ|\bkecid vadanti|\banye tu\b|"
                         r"anyetu|\bapare tu\b|aparetu|\baparas tu\b|aparastu|\bkaścit\s*[\[(](?:śā|śa|rā|bhā)|iti cen na|\bity anye\b|"
                         r"\bity apare\b|ityanye|ityapare|ityeke|kleśo ?'tiricyate|\bupekṣya[mṃ]|vyākhyātavān|"
                         r"vyākhyātavantaḥ|ityekadeśinaḥ|iti pare\b|bhāskar|paroktam|paroktaṃ|iti vācyam|iti vācyaṃ|tivācyam|yattu\b|yat tu\b|"
                         r"\btad asat|tadasat|anyathā vyākhyā|vyākhyānam|vyākhyānaṃ")
MAX_STATEMENT_CHARS = 320
MAX_VERSE_CONSTRUAL_CHARS = 420


def _grammar_words(locus: str) -> list[dict]:
    """The grammar layer's words of a verse, read from its built store (the record verse_grammar returns)."""
    c, v = parse_locus(locus)
    f = GRAMMAR_DIR / f"{c}.{v}.json"
    if not f.exists():
        raise FileNotFoundError(f"grammar record missing: {f} (build the grammar store)")
    return json.loads(f.read_text(encoding="utf-8"))["words"]


def work_name(work_id: str) -> str:
    """The name a selected witness gives a work: its author (Vallabha without the gita/gita caveat)."""
    return re.sub(r"\s*\(.*\)$", "", WORKS[work_id]["author"])


def attribution(work_id: str) -> str:
    """One line per work: author, work, tradition, and the root text a sub-commentary explains."""
    w = WORKS[work_id]
    line = f"{work_name(work_id)}, {w['work']} — {w['tradition']}"
    if w.get("comments_on"):
        line += f"; explains {work_name(w['comments_on'])}"
    if "(gita/gita label)" in w["author"]:
        line += "; author as labelled by the gita/gita edition"
    return line


@dataclass
class _Word:
    """A grammar word as the selection compares it: keys (its forms, sandhi-variable final reduced),
    readings (case and number, or person and number), whether it is indeclinable, a participle, its stem
    and compound members, and the BORI token that holds it."""
    i: int
    form: str
    pada: str
    token: int
    keys: set
    readings: frozenset
    avyaya: bool
    participle: bool
    masc_nom_sg: bool
    stem: str
    members: set
    shared: bool                      # the token holds other grammar words too (neha = na + iha)
    content: bool                     # not a pronoun or particle
    vocative: bool = False


def _word_view(w: dict, words: list[dict], units: list[Unit]) -> _Word:
    a = w.get("analysis") or {}
    shared = sum(1 for x in words if x.get("bori_token") == w.get("bori_token")) > 1
    keys = set()
    for f in (w.get("pada"), a.get("pausal")) + (() if shared else (w.get("form"),)):
        if f:
            keys |= {norm_final(_letters(x)) for x in _restore(f) + [f]}
    keys = {k for k in keys if k}
    pada = w.get("pada") or w["form"]
    if a.get("vibhakti") in _VIB and a.get("vacana") in _VAC:
        cs, nb = _VIB[a["vibhakti"]], _VAC[a["vacana"]]
        r = {("sup", cs, nb)}
        if cs in ("praTamA", "dvitIyA") and (a.get("linga") == "napuṃsakaliṅga" or
                                             "napuṃsakaliṅga" in (a.get("linga_options") or [])):
            r.add(("sup", "dvitIyA" if cs == "praTamA" else "praTamA", nb))     # neuter: nominative = accusative
    else:
        r = set(morph_any(pada))
    krt = a.get("krt") if isinstance(a.get("krt"), dict) else {}
    avyaya = bool(a.get("avyaya")) or a.get("kind") == "avyaya" or (krt or {}).get("name") in ("ktvā", "lyap", "tumun") \
        or (not a.get("vibhakti") and not a.get("lakara") and ("avy",) in r)        # the grammar undecided: purā
    unit = next((u for u in units if u.token == w.get("bori_token")), None)
    members = {norm_word(m) for m in (a.get("members") or []) if m and len(m) >= 3}
    if unit is not None and not shared:
        whole = _letters(a.get("stem") or pada)
        for m in {m for m in unit.stems.values() if m and len(m) >= 3}:
            mb = _letters(m)
            k = whole.find(mb[:-1]) if len(mb) > 3 else whole.find(mb)
            # a member is a part of the word with another part beside it: sa-vijñāna, āsakta-manas; not the
            # word less its affix (prakāśa-ka) or less one letter (a-nāmaya, the negative, is handled apart)
            if (k == 0 and len(whole) - len(mb) >= 3) or k >= 2:
                members.add(norm_word(m))
    return _Word(i=w["i"], form=w["form"], pada=pada, token=w.get("bori_token"), keys=keys,
                 readings=frozenset(r), avyaya=avyaya, participle=(krt or {}).get("name") in _PARTICIPLE,
                 masc_nom_sg=a.get("linga") == "puṃliṅga" and not a.get("linga_options") and
                 a.get("vibhakti") == "prathamā" and a.get("vacana") == "ekavacana",
                 stem=_letters(a.get("stem") or ""), members=members, shared=shared,
                 content=_classify(pada) == "content" and
                 (a.get("stem") or "") not in ("tad", "yad", "idam", "etad", "asmad", "yuṣmad", "kim", "adas"),
                 vocative=a.get("vibhakti") == "sambodhana")


def _same(a: str, b: str) -> bool:
    """Two writings of one form: equal with the sandhi-variable final reduced (and a final nasal doubled
    before a vowel undone: yuñjann); 6+ letters with vowel length confused outside the ending; or the last
    letter changed in sandhi (jñātveti -> jñātva for jñātvā)."""
    a, b = (norm_final(re.sub(r"(ṃn|nn|ṅṅ)$", "n", x)) for x in (a, b))
    if a == b:
        return True
    if len(a) >= 6 and len(b) >= 6 and a[-2:] == b[-2:] and _fold(a[:-2]) == _fold(b[:-2]):
        return True
    return len(a) > 3 and len(a) == len(b) and a[:-1] == b[:-1] and \
        frozenset((a[-1], b[-1])) in _SANDHI_FINALS


# final letters that one word takes in different sandhi (yatate is not yatati)
_SANDHI_FINALS = {frozenset(x) for x in ("iy", "īy", "uv", "ūv", "aā", "ea", "oa", "dt", "nt", "dn", "ṃm", "ṃn",
                                         "ḥs", "ḥr", "ḥo", "sr", "kg", "ṭḍ", "cj", "ct", "jt")}


def _pratika_variants(p: str) -> set:
    p0 = _letters(_strip_iti(p))
    p0 = p0[2:] if p0.startswith("he") and len(p0) > 5 else p0
    out = {p0}
    for t in _TAIL:                                  # kaścideva -> kaścid, jñānamapi -> jñānam
        for q in list(out):
            if q.endswith(t) and len(q) > len(t) + 2:
                out.add(_letters(_strip_iti(q[: -len(t)])))
    out |= {q + "ḥ" for q in out if q.endswith("a") and len(q) >= 4}     # 'madāśraya iti': visarga lost
    return {x for x in out if x}


def _names_word(pratika: str, w: _Word, toks: list[tuple[int, str]]) -> str | None:
    """How a commentary word names grammar word w: "word" (its form in its case and number), "phrase"
    (adjacent verse words written together, mayyāsaktamanāḥ), "member" (a compound member, āsaktaṃ for
    āsaktamanāḥ; not the word less a negative prefix, saṃśayam for asaṃśayam), "sabda" (the word cited as a
    word: sahasraśabdasya, asaṃśayamitipadasya) or None."""
    pv = _pratika_variants(pratika)
    if any(_same(p, k) for p in pv for k in w.keys):
        return "word"
    verse_keys = {_letters(t) for _, t in toks}
    if any(len(k) >= 6 and len(p) >= len(k) + 3 and _same(p[-len(k):], k) and
           not any(_same(p, vk) for vk in verse_keys) for p in pv for k in w.keys):
        return "fused"                # kurvanmadāśrayaḥ; not savijñānaṃ for jñānam (another verse word)
    raw = _letters(pratika)
    m = re.search(r"śabd|itipad|padasya|padena|kāra(?:ḥ|eṇa|asya|o)", raw)
    if m and m.start() >= 2:
        base = _letters(_strip_iti(raw[: m.start()]))
        stem = w.stem
        names = {k for k in w.keys} | ({stem} if len(stem) >= 2 else set()) | w.members
        fb = _fold(base)
        if any(base == k or (len(k) >= 3 and _same(base, k)) or
               (len(k) >= 3 and len(k) - len(base) in (0, 1) and _fold(k).startswith(fb)) for k in names):
            return "sabda"
        # a dvandva of cited words (jñānavijñāna-śabdayoḥ): this word is one side, another verse word the other
        others = [_fold(_letters(t)) for _, t in toks if len(_letters(t)) >= 4]
        for x in names:
            if len(x) < 5:
                continue
            fx = _fold(x)[:-1]
            i = fb.find(fx)
            if i < 0:
                continue
            side = fb[:i] if i else fb[i + len(fx) + 1:]
            if len(side) >= 3 and any(o[:3] == side[:3] and o[:len(fx)] != fx for o in others) and \
                    (i == 0 or i >= 3):
                return "sabda"
    for p in pv:
        for a in range(len(toks)):
            s = ""
            for b in range(a, min(a + 4, len(toks))):
                s += toks[b][1]
                if b > a and toks[a][0] <= w.token <= toks[b][0] and _same(p, s):
                    return "phrase"
    whole = _letters(w.pada)
    for p in pv:
        for mb in w.members:
            if len(mb) >= 4 and mb != whole and _fold(p).startswith(_fold(mb)[:-1]) and len(p) <= len(mb) + 4 \
                    and (p[len(mb) - 1:] in ENDINGS or p[len(mb):] in ENDINGS or _fold(p) == _fold(mb)) \
                    and not whole.startswith(("a" + mb[:3], "an" + mb[:3], "nis" + mb[:3], "nir" + mb[:3],
                                              "niḥ" + mb[:3], "dur" + mb[:3])):
                return "member"
    return None


def _bare(w: str) -> str:
    """A word less fused particles before and after (caivāhameva -> aham)."""
    w = norm_word(w)
    for _ in range(3):
        w0 = w
        w = re.sub(r"^(?:caiv|cāp|tv|hy)(?=[aāiīuū])", "", w)
        w = re.sub(r"^(?:ā)(?=h)", "a", w)
        w = re.sub(r"(?:eva|ev|api|apy|ca)$", "", w) if len(w) > 5 else w
        if w == w0:
            break
    return w


def _drop_iti(w: str) -> str:
    """A gloss word without a fused iti, short words too (eveti -> eva, ceti -> ca)."""
    w = norm_word(w)
    for suf, add in (("īti", "i"), ("ūti", "u"), ("eti", "a"), ("ity", ""), ("iti", "")):
        if w.endswith(suf) and len(w) > len(suf):
            return w[: -len(suf)] + add
    return w


def _strip_fused(word: str, others: set) -> str:
    """A gloss word fused with the next verse word (tubhyamahaṃ -> tubhyam) loses it."""
    n = norm_word(word)
    for k in sorted(others, key=len, reverse=True):
        if len(k) >= 3 and len(n) > len(k) + 2 and norm_final(n).endswith(k):
            return n[: len(n) - len(k)]
    return n


def _synonym_or_vigraha(g: dict, w: _Word, how: str, others: set, text: str) -> tuple[str | None, str]:
    """The category of a stored word gloss for word w, or (None, reason). A vigraha (… yasya saḥ, tena …
    sahitam) must name a member of the word; a synonym is at most two words, or closed by 'ity arthaḥ', and
    its last content word agrees with the word in case and number (gender too for a participle); an
    indeclinable takes an indeclinable, an adverb or an instrumental."""
    t = g["gloss"].strip()
    if "…" in t or "[cite" in t or "(" in t:
        return None, "joined"
    words = [y for x in WORD_TOKEN.finditer(t) for y in re.split(r"(?<=[^\s'’])(?=['’])", x.group(0)) if y]
    nws = [norm_word("a" + x[1:] if x.startswith(("'", "’")) else x) for x in words]     # 'ham = aham
    if any(_LEADIN.search(x) for x in nws):
        return None, "lead-in"
    if _letters(_strip_iti(t)) == _letters(_strip_iti(g["pratika"])):
        return None, "pratīka repeated"
    while nws and any(_same(_letters(nws[0]), k) for k in w.keys):
        nws = nws[1:]                                 # 'mayi parameśvare …': the word repeated, then its gloss
    if nws and _ADVERB_IDIOM.match(" ".join(nws)) and how != "phrase":
        return "adverb", ""
    if not nws or not _content(nws, set()):
        return None, "particle or pronoun only"
    after = text[g["span"][1]: g["span"][1] + 16]
    closed = bool(re.match(r"\s*(?:ity|iti)\s*(?:arthaḥ|bhāvaḥ)|\s*tyarthaḥ", after)) or \
        bool(_CLOSER_END.search(" ".join(nws)))
    joined = " ".join(nws)
    rel = any(x in RELATIVE or x in RELATIVE_NOM for x in nws[:6])
    sahita = re.search(r"(?:sahit|yukt)", joined) and any(x in ("tena", "tayā", "taiḥ") or
                                                         x.endswith(("ena", "eṇa", "ayā")) for x in nws)
    gen = any(x in ("tasya", "tasyāḥ", "tayoḥ", "teṣāṃ", "teṣām", "tāsāṃ", "tāsām") for x in nws[:2])
    names_member = how == "member" or any(_fold(mb)[:max(3, len(mb) - 2)] in _fold(_letters(x))
                                          for x in nws for mb in w.members if len(mb) >= 3)
    if rel or sahita or (gen and names_member and w.members):
        if names_member:
            return "vigraha", ""
        return None, "vigraha of another word"
    if how == "phrase":
        return None, "phrase pratīka"
    if _ADVERB_IDIOM.match(joined):
        return "adverb", ""
    if any(_META.search(x) for x in nws if not _CLOSER_END.search(x)) or \
            any(_INNER_ITI.search(_CLOSER_END.sub("", x)) for x in nws):
        return None, "statement word"
    if any(x in ("na", "natu", "nahi", "naca") for x in nws):
        return None, "negation"
    core = [_CLOSER_END.sub("", x).strip() if _CLOSER_END.search(x) else x for x in nws]
    core = [_drop_iti(x) for x in core if x]
    core = [x for x in core if norm_final(_bare(x)) not in _PRON_F]
    core = [x for x in core if len(_letters(x)) > 2 and x not in STOP and x not in GLUE and x not in CONNECTIVE
            and x != "san" and norm_final(x) not in _PRON_F and norm_final(x) not in _PART_F and not _SARVA.match(x)]
    if not core:
        return None, "particle or pronoun only"
    if any(_same(_letters(x), k) for x in core for k in w.keys):
        return None, "the word itself again"
    if w.stem not in ("asmad", "yuṣmad") and any(norm_final(x) in _PERSONAL for x in nws):
        return None, "a sentence (I, you)"
    if w.stem in ("asmad", "yuṣmad") and re.match(r"(?:ma[dtcjn]|tva[dtcjn])", _letters(core[-1])):
        return None, "a compound of the pronoun, not its gloss"
    if re.match(r"\s*\S*(?:itivat|tivat)\b", text[g["span"][1]: g["span"][1] + 30]):
        return None, "an analogy"
    if not (len(core) <= 2 or closed):
        return None, "long"
    if how == "member" and len(core) > 2:
        return None, "long"
    if any(_same(_letters(x), k) for x in core for k in others):
        return None, "another verse word"
    last = _strip_fused(core[-1], others)
    if len(w.stem) >= 3 and _letters(last).startswith(w.stem) and _letters(last)[len(w.stem):] in ENDINGS:
        return None, "another case of the word"
    if how == "member" and any(len(mb) >= 4 and _fold(_letters(x)).startswith(_fold(mb)[:-1]) and
                               not _fold(_letters(_strip_iti(g["pratika"]))).startswith(_fold(mb)[:-1])
                               for x in core for mb in w.members):
        return None, "another member of the word"
    lr = morph(last)
    if lr and all(x[0] == "avy" for x in lr) and len(core) > 1:
        lr = morph(_strip_fused(core[0], others)) or lr
    if w.avyaya:
        for x in core:
            xr = morph(x)
            if xr and not any(t[0] == "avy" for t in xr) and \
                    not re.search(r"(?:tayā|tvena|taḥ|vat|am|aṃ|eṇa|ena|ayā|ya|tvā)$", x):
                return None, "case"
        return "synonym", ""
    pr = morph(_letters(_strip_iti(g["pratika"]))) if how == "member" else w.readings
    if any(x[0] == "tin" for x in pr) and not any(x[0] == "sup" for x in pr):
        if lr and not _agrees(lr, pr):
            return None, "person or number"
        return "synonym", ""
    if lr and any(x[0] == "sup" for x in lr) and pr and not _agrees(lr, pr):
        return None, "case"
    if lr and all(x[0] == "tin" for x in lr):
        return None, "verb"
    if w.participle and w.masc_nom_sg and re.search(r"(?:am|aṃ)$", last) and not re.search(r"(?:am|aṃ)$", w.pada):
        return None, "gender"
    return "synonym", ""


def _vigraha_cut(text: str) -> str:
    """A vigraha to its correlative (… āśrayo yasya saḥ), or to its relative when no correlative follows
    within three words (ahameva parameśvara āśrayo yasya | tu natu …)."""
    ws = [(m.start(), m.end(), norm_word(m.group(0))) for m in WORD_TOKEN.finditer(text)]
    rel = next((k for k, x in enumerate(ws) if x[2] in RELATIVE or x[2] in RELATIVE_NOM), None)
    if rel is None:
        return text
    cor = next((k for k in range(rel + 1, min(len(ws), rel + 4)) if ws[k][2] in CORRELATIVE), None)
    end = ws[cor if cor is not None else rel][1]
    if cor is not None and cor + 1 < len(ws) and ws[cor + 1][2][:4] == (ws[0][2][:4] if ws else ""):
        end = ws[cor + 1][1]
    return text[:end]


def _fused_parts(tok: str, wv: list, nm) -> list:
    """Verse words written together with commentary letters between none (kaścidvettyeveti -> kaś cit,
    vetti): a split of the word whose two sides each name a verse word. nm(text, word) names a word."""
    t = _letters(tok)
    if len(t) < 8:
        return []
    for cut in range(4, len(t) - 3):
        left = [w for w in wv if nm(t[:cut], w)]
        if not left:
            continue
        right = [w for w in wv if nm(t[cut:], w) or nm(t[cut:] + "i", w)]
        if right:
            return left + right
    return []


def _verse_tokens(words: list[dict]) -> list[tuple[int, str]]:
    toks = []
    for x in words:
        if not toks or toks[-1][0] != x.get("bori_token"):
            toks.append((x.get("bori_token"), _letters(x["form"])))
    return toks


def _sentences(text: str) -> list[tuple[int, int]]:
    """Sentences of a passage: clauses cut at the daṇḍa (outside citations), and after 'ity arthaḥ'."""
    out = []
    for a, b in _clauses(text):
        pos = a
        for m in re.finditer(r"(?:ity|iti)\s*(?:arthaḥ|bhāvaḥ)|tyarthaḥ|tibhāvaḥ", text[a:b]):
            out.append((pos, a + m.end()))
            pos = a + m.end()
        if text[pos:b].strip():
            out.append((pos, b))
    return [(a + len(text[a:b]) - len(text[a:b].lstrip()), b) for a, b in out if text[a:b].strip()]


def _statements(rec: dict, wv: list[_Word], toks) -> tuple[dict, list]:
    """Statements about verse words cut from the passages by sentence: {grammar i: [(kind, work, text,
    passage, span, alignment)]}, and the verse-level construals [(work, text, n_words, passage, span)]."""
    per: dict[int, list] = {}
    verse_level = []
    memo: dict = {}

    def nm(t: str, w: _Word):
        if (t, w.i) not in memo:
            memo[(t, w.i)] = _names_word(t, w, toks)
        return memo[(t, w.i)]
    for pi, p in enumerate(rec["passages"]):
        text = p["text"]
        lead_targets: set = set()
        sents = _sentences(text)
        for si, (a, b) in enumerate(sents):
            s = text[a:b].strip(" .,;:!?–-")
            prev_lead, lead_targets = lead_targets, set()
            ws0 = [m.group(0) for m in WORD_TOKEN.finditer(s)]
            if ws0 and re.search(r"(?:iti|ity|īti|eti|ūti)$", norm_word(ws0[-1])):
                # a sentence that is only a pratīka ('idam iti |'), or ends by quoting one after 'āha' (… ity
                # ata āha idam iti |): the next sentence is about that word
                ah = next((k for k in range(len(ws0) - 1, -1, -1) if _AHA.search(norm_word(ws0[k]))), None)
                tail = ws0 if len(ws0) <= 3 else (ws0[ah + 1:] if ah is not None and len(ws0) - ah <= 4 else [])
                lead_targets = {w.i for w in wv for t in tail if nm(t, w)}
                if len(ws0) <= 3:
                    continue
            lead_targets_cur = prev_lead
            if len(s) < 8 or re.search(r"āśa[ṃṅ]k", s):
                continue
            ws = [(m.start(), m.group(0)) for m in WORD_TOKEN.finditer(s)]
            verse_spans = [(st, st + len(t)) for st, t in ws if any(nm(t, w) == "word" for w in wv)]

            def marker(rx):
                return any(not any(a2 <= m.start() < b2 for a2, b2 in verse_spans) for m in rx.finditer(s))
            kind = "dispute" if marker(_ST_DISPUTE) else "construal" if marker(_ST_CONSTRUAL) else \
                "derivation" if marker(_ST_DERIVATION) else None
            if kind is None:
                continue
            ws = [(m.start(), m.group(0)) for m in WORD_TOKEN.finditer(s)]
            named, marked = {}, set()
            times: dict[int, int] = {}
            pos: dict[int, list] = {}
            run_marked: set = set()
            other_cited = False                  # the sentence cites a word that is not in the verse (itiśabdaḥ)
            for k, (_, tok) in enumerate(ws):
                if tok.startswith("["):
                    continue
                hits_k = [(w, nm(tok, w)) for w in wv]
                hits_k = [(w, h) for w, h in hits_k if h]
                if not hits_k:
                    for w in _fused_parts(tok, wv, nm):         # kaścidvettyeveti: kaś cid + vetti
                        named.setdefault(w.i, "fused")
                        times[w.i] = times.get(w.i, 0) + 1
                nxt = norm_word(ws[k + 1][1]) if k + 1 < len(ws) else ""
                fused_iti = re.search(r"(?:iti|īti|eti|ūti|ity)$", norm_word(tok)) is not None
                # a member, or a pronoun or particle, is named in a statement only as a cited word (āsakteti,
                # hiśabdaḥ), never by occurring in the commentator's own sentence (sarvam, ca, iti)
                hits_k = [(w, h) for w, h in hits_k if
                          (h != "member" or fused_iti or nxt.startswith(("ity", "iti"))) and
                          (w.content or h == "sabda")]
                if not hits_k and re.search(r"śabd(?:a[ḥs]|o|asya|ena|ayoḥ|au)", norm_word(tok)) and \
                        len(_letters(tok)) >= 6:
                    other_cited = True
                for w, how in hits_k:
                    times[w.i] = times.get(w.i, 0) + 1
                    pos.setdefault(w.i, []).append(k)
                    named.setdefault(w.i, how)
                    if how in ("sabda", "phrase") or fused_iti or re.search(r"(?:śabd|pad)", norm_word(tok)[-8:]) \
                            or nxt.startswith(("ity", "iti")):
                        marked.add(w.i)
                        run = {w.i}
                        j = k - 1                     # 'asaṃśayaṃ samagram ity ubhayaṃ': the run before iti
                        while j >= 0 and (fused_iti or nxt.startswith(("iti", "ity"))):
                            prev = [x for x in wv if nm(ws[j][1], x) and (x.content or nm(ws[j][1], x) == "phrase")]
                            if not prev:
                                break
                            run |= {x.i for x in prev}
                            j -= 1
                        if len(run) > 1:              # a vocative inside a quoted clause is not its subject
                            run = {x.i for x in wv if x.i in run and not x.vocative}
                            run_marked |= run
                        marked |= run
            # a repeated form (kaś cit … kaś cin) named in a sentence that also names a neighbour of only one
            # occurrence (kaścinmāṃ vetti) means that occurrence
            rep = [x for x in wv if x.i in named and any(y.i != x.i and y.token != x.token and y.keys & x.keys
                                                         for y in wv)]
            if rep:
                single = [x for x in wv if x.i in named and x not in rep]
                anchored = {x.i for x in rep for y in single if abs(y.token - x.token) <= 2 and
                            any(abs(a2 - b2) <= 2 for a2 in pos.get(x.i, []) for b2 in pos.get(y.i, []))}
                if anchored:
                    for x in rep:
                        if x.i not in anchored:
                            named.pop(x.i, None)
                            marked.discard(x.i)
            # 'kaścinmāṃ vetti ityatra kaścideva …': the quoted clause is the locus; the word named again is
            # the one the statement is about
            again = {i for i in marked if times.get(i, 0) >= 2}
            if again and len(marked) > len(again):
                marked = again
            elif len({frozenset(x.keys) for x in wv if x.i in run_marked}) >= 3 and not again:
                marked -= run_marked    # a quoted clause (naite sṛtī pārtha iti …): about the clause, not a word
            content = {i for i in named if any(x.i == i and x.content for x in wv)}
            if kind == "construal" and len(content) >= 3 and len(s) <= MAX_VERSE_CONSTRUAL_CHARS and \
                    re.search(r"(?:saṃ|sam)bandh|anvay|vākyadvay|vākyabhed", s):
                verse_level.append((p["work"], s, len(content), pi, [a, b]))
                continue
            if len(s) > MAX_STATEMENT_CHARS:
                continue
            nxt_s = [m.group(0) for m in WORD_TOKEN.finditer(text[sents[si + 1][0]:sents[si + 1][1]])] \
                if si + 1 < len(sents) else []
            forward = set()
            if 2 <= len(nxt_s) <= 5 and _AHA.search(norm_word(nxt_s[-2] if len(nxt_s) > 1 else "")) is None and \
                    any(_AHA.search(norm_word(x)) for x in nxt_s[:-1]) and \
                    re.search(r"(?:iti|ity|īti|eti|ūti)$", norm_word(nxt_s[-1])):
                forward = {w.i for w in wv for t in nxt_s[-2:] if nm(t, w)}   # the question X answers
            if other_cited:             # the sentence is about another word cited as a word (yogiśabdaḥ):
                marked = {i for i in marked if named.get(i) == "sabda"}     # only words cited the same way
            targets = marked or (set() if other_cited else (lead_targets_cur or forward))
            if kind == "dispute" and len(content) <= 2:
                targets = targets | {i for i in content if named.get(i) in ("word", "sabda")}
            for i in targets:
                align = "ambiguous" if len(targets) > 1 else ("exact" if named.get(i) == "word" else "by_pratika")
                per.setdefault(i, []).append((kind, p["work"], s, pi, [a, b], align))
    return per, verse_level


def _item(text: str, works: list[str], kind: str, alignment: str, src: list, provenance: bool) -> dict:
    it = {"text": text, "works": works, "kind": kind, "alignment": alignment}
    if provenance:
        it["sources"] = src
    return it


def _merge(raw: list[tuple], provenance: bool) -> list[dict]:
    """Identical text (letters compared) from several works is one item naming every work, in WORKS order;
    raw = [(text, work_id, kind, alignment, source)]."""
    order = list(WORKS)
    by: dict[str, dict] = {}
    for text, work, kind, align, src in raw:
        key = re.sub(rf"[^{IAST_LETTERS}]", "", norm_word(text))
        d = by.setdefault(key, {"text": text, "works": [], "kind": kind, "alignment": align, "src": []})
        if work not in d["works"]:
            d["works"].append(work)
        d["src"].append(src)
        if align == "ambiguous":
            d["alignment"] = "ambiguous"
    items = sorted(by.values(), key=lambda d: min(order.index(x) for x in d["works"]))
    return [_item(d["text"], [work_name(x) for x in sorted(d["works"], key=order.index)], d["kind"],
                  d["alignment"], d["src"], provenance) for d in items]


def _select(locus: str, record: dict | None = None, words: list[dict] | None = None, provenance: bool = False,
            members_for: dict | None = None) -> dict:
    rec = record or verse_witnesses(locus)
    words = words if words is not None else _grammar_words(locus)
    _, units = verse_units(rec["verse"])
    wv = [_word_view(w, words, units) for w in words]
    for w in wv:
        if members_for and members_for.get(w.i):
            w.members |= {norm_word(m) for m in members_for[w.i] if len(m) >= 3}
    toks = _verse_tokens(words)
    stmts, verse_level = _statements(rec, wv, toks)
    out = {}
    for w in wv:
        others = {k for x in wv if x.i != w.i and x.token != w.token for k in x.keys if len(k) >= 3}
        raw = {"vigraha": [], "construal": [], "disputes": [], "synonyms": []}
        for g in rec["word_glosses"]:
            if g["token"] != w.token and w.token not in (g.get("tokens") or []):
                continue
            how = _names_word(g["pratika"], w, toks)
            if how is None:
                continue
            text = rec["passages"][g["passage"]]["text"]
            cat, _why = _synonym_or_vigraha(g, w, how, others, text)
            if cat is None:
                continue
            align = "exact" if how == "word" and not w.shared else "by_pratika"
            src = {"work": g["work"], "passage": g["passage"], "span": g["span"]}
            gl = g["gloss"].strip()
            ks = [x.group(0) for x in WORD_TOKEN.finditer(gl)]
            while ks and any(_same(_letters(norm_word(ks[0])), k) for k in w.keys):
                gl = gl[gl.index(ks[0]) + len(ks[0]):].strip(" ,")
                ks = ks[1:]
            if cat == "vigraha":
                raw["vigraha"].append((_vigraha_cut(gl), g["work"], "vigraha", align, src))
            elif cat == "adverb":
                raw["construal"].append((gl, g["work"], "adverb (yathā … tathā)", align, src))
            else:
                raw["synonyms"].append((gl, g["work"], "synonym", align, src))
        for kind, work, s, pi, span, align in stmts.get(w.i, []):
            src = {"work": work, "passage": pi, "span": span}
            raw["disputes" if kind == "dispute" else "construal"].append((s, work, kind, align, src))
        out[w.i] = {k: _merge(v, provenance) for k, v in raw.items()}
    # one verse-level construal per work: the sentence naming the most verse words
    best: dict[str, tuple] = {}
    for work, s, n, pi, span in verse_level:
        if work not in best or n > best[work][1]:
            best[work] = (s, n, pi, span)
    vc = _merge([(s, w, "verse construal", "by_pratika", {"work": w, "passage": pi, "span": span})
                 for w, (s, n, pi, span) in best.items()], provenance)
    return {"rec": rec, "words": words, "per_word": out, "verse_construal": vc}


def witnesses_for_word(locus: str, i: int, members=None, *, record: dict | None = None,
                       words: list[dict] | None = None, provenance: bool = False) -> dict:
    """The commentaries' material on one grammar word, for the witness stage (M4) and the word studies.

    Input: a BORI locus "C.V"; `i`: the grammar layer's word index in that verse (verse_grammar(locus)
    ["words"][i]); `members`: the word's compound members, if the caller knows more than the grammar record;
    `record`, `words`: the witness record and the grammar words, when the caller has them (read otherwise).
    Output: {"word": {"i", "form", "pada"}, "vigraha": [...], "construal": [...], "disputes": [...],
    "synonyms": [...]}; each item {text, works: [author names], kind, alignment}, plus `sources`
    [{work, passage, span}] when provenance=True (never for the model).
    - The word's glosses are the record's word glosses of its BORI token whose pratīka names it (its form
      in its case and number, a compound member, or the word cited as a word); a pratīka of a different
      word, another case of it, or verse words written together ('jñātveha') is not this word's.
    - vigraha: a relative clause or 'tena … sahitam' naming a member of the word.
    - synonyms: at most two words, or closed by 'ity arthaḥ'; the last content word agrees with the word
      (case and number; person and number for a verb; gender for a participle; an indeclinable takes an
      indeclinable, adverb or instrumental). Dropped: a pratīka repeated, a particle, pronoun or verb
      alone, another verse word, a lead-in ('ity ata āha', 'āśaṅkya'), a statement word ('saṃbandhaḥ',
      'vivakṣitam'), a joined fragment ('…'), a negation.
    - construal: the sentence (to the daṇḍa or 'ity arthaḥ', at most 320 characters) stating which word
      this one goes with, kriyāviśeṣaṇa or adjective, adhyāhāra, or its derivation, naming the word as a
      pratīka; and the commentators' adverb idiom 'yathā syāt tathā'.
    - disputes: such a sentence that argues against or reports another reading.
    - Identical text from several works (a sub-commentary quoting its root) is one item naming them all.
    - alignment: "exact" (the word's own token and form), "by_pratika" (a member, the word cited as a
      word, or a token of several words), "ambiguous" (one statement naming several words).
    Failure: ValueError for a malformed locus; IndexError when i is not a word of the verse;
    FileNotFoundError when the grammar or commentary store lacks the verse."""
    c, v = parse_locus(locus)
    sel = _select(vref(c, v), record, words, provenance, {i: members} if members else None)
    w = next((x for x in sel["words"] if x["i"] == i), None)
    if w is None:
        raise IndexError(f"{locus}: no grammar word {i}")
    return {"word": {"i": i, "form": w["form"], "pada": w.get("pada")}, **sel["per_word"][i]}


def verse_witnesses_selected(locus: str, *, record: dict | None = None, words: list[dict] | None = None,
                             provenance: bool = False) -> dict:
    """The witness material of a verse for M4: {"verse", "text", "words": [{"i", "form", "pada", "vigraha",
    "construal", "disputes", "synonyms"}] (only words with material), "verse_construal": [at most one
    sentence per work naming three or more verse words and how they are construed], "works": {author name:
    attribution line} for every work cited}. No file loci, paths, spans or schema (spans only with
    provenance=True). Failure as witnesses_for_word."""
    c, v = parse_locus(locus)
    sel = _select(vref(c, v), record, words, provenance)
    rec = sel["rec"]
    out_words = []
    for w in sel["words"]:
        m = sel["per_word"][w["i"]]
        if any(m.values()):
            out_words.append({"i": w["i"], "form": w["form"], "pada": w.get("pada"), **m})
    cited = {n for w in out_words for k in ("vigraha", "construal", "disputes", "synonyms") for it in w[k]
             for n in it["works"]} | {n for it in sel["verse_construal"] for n in it["works"]}
    works = {work_name(x): attribution(x) for x in WORKS if work_name(x) in cited}
    return {"verse": rec["verse"], "text": rec["text"], "words": out_words,
            "verse_construal": sel["verse_construal"], "works": works}


# ------------------------------------------------------------------------------------------- terms
def _verify_quote(locus: str, quote: str) -> bool | None:
    q = re.sub(rf"[^{IAST_LETTERS}]", "", norm_word(nfc(quote)))[:40]
    if not q:
        return None
    m = re.search(r"#id=(\d+)", locus)
    if m:
        rec = next((r for r in gg_records() if r["id"] == int(m[1])), None)
        if not rec:
            return False
        t = re.sub(rf"[^{IAST_LETTERS}]", "", norm_word(nfc(deva_to_iast(rec["description"]))))
        return q[:30] in t
    m = re.match(r"(\S+?):(\d+)(?:-(\d+))?", locus)
    if not m:
        return None
    path = Path(m[1])
    if not path.is_absolute():
        path = DEV / "vedanta-timeline/data/sources/sanskrit" / m[1]
    if not path.exists():
        return False
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    a, b = int(m[2]), int(m[3] or m[2])
    t = " ".join(lines[max(a - 3, 0):b + 2])
    t = deva_to_iast(t) if _DEVA_RE.search(t) else t
    t = re.sub(rf"[^{IAST_LETTERS}]", "", norm_word(nfc(t)))
    return q[:30] in t


def term_passages(term: str) -> dict:
    """See the module docstring."""
    f = OUT_DIR / "term_index.json"
    if not f.exists():
        raise FileNotFoundError(f"term index missing: {f} (run the build)")
    idx = json.loads(f.read_text(encoding="utf-8"))
    t = nfc(term.strip())
    key = t if t in idx else next((k for k, v in idx.items() if t in v.get("forms", [])), None)
    if key is None:
        raise KeyError(f"term {term!r} is not in the term index ({len(idx)} terms)")
    return {"term": key, **idx[key]}


def build_term_index(src: Path) -> dict:
    d = json.loads(src.read_text(encoding="utf-8"))
    out, checked = {}, [0, 0]
    for term, v in d.items():
        dps = []
        for x in v.get("defining_passages", []):
            q = nfc(deva_to_iast(x["quote"]) if _DEVA_RE.search(x["quote"]) else x["quote"])
            ok = _verify_quote(x["locus"], x["quote"])
            checked[0] += ok is True
            checked[1] += 1
            dps.append({**x, "quote": q, "verified": ok})
        out[nfc(term)] = {**v, "defining_passages": dps}
    return {"index": out, "verified": checked}


# ------------------------------------------------------------------------------------------- build
def library_report(lib: Library) -> dict:
    """Coverage and cleaning counts of the loaded library (for _build.json and the B2 report)."""
    cov: dict[str, set] = {}
    for p in lib.passages:
        cov.setdefault(p.work, set()).update(p.covers)
    groups = [p for p in lib.passages if len(p.covers) > 1]
    variants: dict[str, int] = {}
    for p in lib.passages:
        for v in p.variants:
            variants[v["kind"]] = variants.get(v["kind"], 0) + 1
    nc: dict[str, int] = {}
    for x in lib.no_comment:
        r = x["reason"].split(":")[0]
        nc[r] = nc.get(r, 0) + 1
    return {
        "works": len(cov), "passages": len(lib.passages),
        "verses_per_work": {w: len(c) for w, c in sorted(cov.items())},
        "grouped_passages": len(groups), "verse_copies_saved": sum(len(p.covers) - 1 for p in groups),
        "avatarana_moved_from_gita_gita": sum(1 for p in lib.passages for n in p.notes if n.startswith("avatarana moved")),
        "passages_with_avatarana": sum(1 for p in lib.passages if p.avatarana),
        "variants_by_kind": variants,
        "citations_rewritten": sum(p.citations for p in lib.passages),
        "no_comment_by_reason": nc,
        "stray_question_marks_left": sum(p.text.count("?") for p in lib.passages),
        "verses_with_no_passage": [r for r, idx in lib.by_verse.items() if not idx],
    }


def build_all(out_dir: Path = OUT_DIR, refs: list[str] | None = None, term_src: Path | None = None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    if term_src is None:
        term_src = SCRATCH / "term_index.json"
    q_src = term_src.parent / "gita_quotations.json"
    report = {}
    if term_src.exists():
        ti = build_term_index(term_src)
        (out_dir / "term_index.json").write_text(json.dumps(ti["index"], ensure_ascii=False, indent=1), encoding="utf-8")
        report["term_index"] = {"terms": len(ti["index"]), "quotes_verified": ti["verified"]}
    else:
        report["term_index"] = {"missing": str(term_src)}
    if q_src.exists():
        (out_dir / "gita_quotations.json").write_text(q_src.read_text(encoding="utf-8"), encoding="utf-8")
        _quotations.cache_clear()
    lib = library()
    report["library"] = {**lib.stats, **library_report(lib)}
    refs = refs or verse_keys()
    counts = {"verses": 0, "passages": 0, "glosses": 0, "variants": 0, "glosses_by_kind": {},
              "tokens": 0, "content_tokens_without_gloss": 0}
    for ref in refs:
        rec = build_record(ref)
        for g in rec["word_glosses"]:
            counts["glosses_by_kind"][g["kind"]] = counts["glosses_by_kind"].get(g["kind"], 0) + 1
        _, units = verse_units(ref)
        glossed = {g["token"] for g in rec["word_glosses"]} | {t for g in rec["word_glosses"] for t in g.get("tokens", [])}
        counts["tokens"] += len(units)
        counts["content_tokens_without_gloss"] += sum(1 for u in units if u.kind == "content" and u.token not in glossed)
        (out_dir / f"{ref}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        counts["verses"] += 1
        counts["passages"] += len(rec["passages"])
        counts["glosses"] += len(rec["word_glosses"])
        counts["variants"] += sum(len(p["variants"]) for p in rec["passages"])
    report["counts"] = counts
    report["vidyut"] = dict(VIDYUT_STATS)
    report["seconds"] = round(time.time() - t0, 1)
    report["excluded"] = EXCLUDED
    (out_dir / "_build.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Gītā commentary witnesses (commentary-witness-v2)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="build all 700 verse records (or --verses C.V …)")
    b.add_argument("--verses", nargs="*")
    b.add_argument("--out", type=Path, default=OUT_DIR)
    b.add_argument("--term-index", type=Path, default=None)
    s = sub.add_parser("verse", help="print the record of one verse")
    s.add_argument("locus")
    s.add_argument("--glosses", action="store_true", help="print only the word glosses, one per line")
    t = sub.add_parser("term", help="print the defining passages of a term")
    t.add_argument("term")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        print(json.dumps(build_all(a.out, a.verses, a.term_index), ensure_ascii=False, indent=1))
    elif a.cmd == "verse":
        r = verse_witnesses(a.locus)
        if a.glosses:
            for g in r["word_glosses"]:
                print(f"[{g['token']}] {g['pada']:<22} {g['work']:<16} {g['kind']:<10} {g.get('member') or '':<10} "
                      f"{g['pratika']} → {g['gloss'][:140]}")
        else:
            print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print(json.dumps(term_passages(a.term), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
