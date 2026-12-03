#!/usr/bin/env python3
"""Build the verified Gītā-quotation registry for Chinmayananda's reader.

The printed scan remains the authority for what Chinmayananda quoted and how he
translated it.  The local BORI mūla is the comparison witness used to repair
OCR script and identify misprinted or recension-shifted loci.  A historical
Sūtrakṛt packet is retained only as a quarantined disagreement aid; it cannot
approve a token or enter the public payload. Public analysis is independently
derived from the BORI context and traditional grammar.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import difflib
import hashlib
import json
import re
import unicodedata
import urllib.request
from pathlib import Path

from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate


ROOT = Path(__file__).resolve().parents[1]
COMMENTARY_PATH = ROOT / "gita/vishnu-sahasranama/chinmayananda.json"
GITA_PATH = ROOT / "data/sources/sanskrit/vedanta/bhagavadgita_mula_bori.txt"
ANALYSIS_PACKET_PATH = ROOT / "data/sources/sanskrit/vedanta/bhagavadgita_sutrakrit_word_analysis.json"
OUTPUT_PATH = ROOT / "gita/vishnu-sahasranama/commentary-quotes.json"
SUTRAKRIT_URL = "https://gita.ekrasworks.com/api/v1/verse/{chapter}/{verse}"

ROMAN = {
    "I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6,
    "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11, "XII": 12,
    "XIII": 13, "XIV": 14, "XV": 15, "XVI": 16, "XVII": 17,
    "XVIII": 18,
}
REF_RE = re.compile(
    r"Gītā(?:\s*(?:Ch(?:apter)?\.?))?[\s,.:—–-]*"
    r"(XVIII|XVII|XVI|XIV|XIII|XII|XI|XV|VIII|VII|VI|IV|III|II|IX|X|V|I|\d{1,2})"
    r"[\s,.:—–-]*(?:St(?:anza)?\.?)?[\s,.:—–-]*(\d{1,2})",
    re.I,
)
DEVA_RE = re.compile(r"[\u0900-\u097f][\u0900-\u097f\u200c\u200d\s।॥,;:…\-–—()]+")
GITA_LINE_RE = re.compile(r"(.+?)\s+Bhg_(\d{2})\.(\d{3})([ac])\b")
ENGLISH_HINTS = {
    "a", "all", "am", "and", "are", "as", "be", "being", "but", "by", "can",
    "does", "for", "from", "has", "have", "he", "him", "his", "i", "in", "is",
    "it", "me", "my", "no", "not", "of", "one", "or", "shall", "that", "the",
    "their", "them", "there", "they", "this", "those", "to", "was", "which",
    "who", "will", "with", "you", "your",
}

BINDINGS_PATH = ROOT / "gita/vishnu-sahasranama/commentary-quote-source-bindings.json"
EXPECTED_QUOTE_COUNT = 142


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def commentary_quote_source_sha256(commentary: dict) -> str:
    """Hash only numbered Full commentary, not the separate Simplified layer."""
    rows = [
        {"number": row["number"], "commentary": row["commentary"]}
        for row in commentary.get("names", [])
    ]
    payload = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def compact_key(text: str) -> str:
    return re.sub(r"[^a-zāīūṛṝḷṅñṭḍṇśṣṃḥ]", "", text.lower())


def english_key(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", ascii_text)


def binding_anchor(record: dict) -> tuple[int, str, str]:
    anchor = record["anchor"] if "anchor" in record else record
    return (
        anchor["name_number"],
        anchor["canonical_locus"],
        anchor["canonical_iast"],
    )


def validate_quote_bindings(payload: dict) -> list[dict]:
    """Validate the closed source binding contract before generation."""
    if payload.get("schema_version") != 1 or payload.get("kind") != "chinmayananda-gita-quote-source-bindings":
        raise ValueError("quote source bindings have an invalid schema")
    bindings = payload.get("bindings")
    if not isinstance(bindings, list) or len(bindings) != EXPECTED_QUOTE_COUNT:
        raise ValueError(f"quote source bindings must contain exactly {EXPECTED_QUOTE_COUNT} rows")
    if payload.get("baseline", {}).get("quote_count") != EXPECTED_QUOTE_COUNT:
        raise ValueError("quote source binding baseline has an invalid quote count")
    ids = [binding.get("id") for binding in bindings]
    if len(ids) != len(set(ids)) or any(not isinstance(quote_id, str) or not quote_id for quote_id in ids):
        raise ValueError("quote source binding IDs are not unique and complete")
    grouped: dict[tuple[int, str, str], list[dict]] = {}
    for binding in bindings:
        anchor = binding.get("anchor")
        if not isinstance(anchor, dict) or set(anchor) - {
            "name_number", "canonical_locus", "canonical_iast", "occurrence_ordinal",
        }:
            raise ValueError(f"{binding.get('id')}: invalid stable anchor")
        try:
            key = binding_anchor(binding)
        except (KeyError, TypeError) as error:
            raise ValueError(f"{binding.get('id')}: incomplete stable anchor") from error
        if not isinstance(key[0], int) or not all(isinstance(value, str) and value for value in key[1:]):
            raise ValueError(f"{binding.get('id')}: invalid stable anchor values")
        translation = binding.get("chinmayananda_translation")
        if translation is not None and (not isinstance(translation, str) or not translation.strip()):
            raise ValueError(f"{binding.get('id')}: translation must be a nonempty string or null")
        grouped.setdefault(key, []).append(binding)
    for key, group in grouped.items():
        ordinals = [binding["anchor"].get("occurrence_ordinal") for binding in group]
        if len(group) == 1 and ordinals[0] is not None:
            raise ValueError(f"{group[0]['id']}: occurrence ordinal is only allowed for duplicate anchors")
        if len(group) > 1:
            if not all(isinstance(ordinal, int) for ordinal in ordinals) or sorted(ordinals) != list(range(len(group))):
                raise ValueError(f"{key}: duplicate stable anchors require contiguous occurrence ordinals")
    return bindings


def load_quote_bindings(path: Path = BINDINGS_PATH) -> list[dict]:
    return validate_quote_bindings(json.loads(path.read_text(encoding="utf-8")))


def bind_quotes(quotes: list[dict], bindings: list[dict], commentary: dict) -> list[dict]:
    """Apply frozen identities and author translations by stable quote anchor."""
    source_by_name = {row["number"]: row["commentary"] for row in commentary["names"]}
    candidates: dict[tuple[int, str, str], list[dict]] = {}
    expected: dict[tuple[int, str, str], list[dict]] = {}
    for quote in quotes:
        candidates.setdefault(binding_anchor(quote), []).append(quote)
    for binding in bindings:
        expected.setdefault(binding_anchor(binding), []).append(binding)
    if set(candidates) != set(expected):
        missing = sorted(set(expected) - set(candidates))
        extra = sorted(set(candidates) - set(expected))
        raise ValueError(f"quote source binding anchors differ: missing={missing[:3]} extra={extra[:3]}")
    bound = []
    for anchor, candidate_group in candidates.items():
        binding_group = expected[anchor]
        if len(candidate_group) != len(binding_group):
            raise ValueError(f"{anchor}: quote source binding occurrence count differs")
        binding_group = sorted(
            binding_group,
            key=lambda binding: binding["anchor"].get("occurrence_ordinal", 0),
        )
        for quote, binding in zip(candidate_group, binding_group, strict=True):
            translation = binding["chinmayananda_translation"]
            source = source_by_name.get(quote["name_number"], "")
            if translation is not None and english_key(translation) not in english_key(source):
                raise ValueError(f"{binding['id']} translation does not replay Chinmayananda's commentary")
            quote["id"] = binding["id"]
            quote["chinmayananda_translation"] = translation
            bound.append(quote)
    ids = [quote["id"] for quote in bound]
    expected_ids = {binding["id"] for binding in bindings}
    if len(ids) != EXPECTED_QUOTE_COUNT or len(ids) != len(set(ids)) or set(ids) != expected_ids:
        raise ValueError("quote source binding IDs do not close over the generated registry")
    return bound


def locus_text(locus: tuple[int, int]) -> str:
    return f"Gītā {locus[0]}.{locus[1]}"


def parse_locus(match: re.Match[str]) -> tuple[int, int]:
    chapter_text = match.group(1)
    chapter = int(chapter_text) if chapter_text.isdigit() else ROMAN[chapter_text.upper()]
    return chapter, int(match.group(2))


def load_gita() -> dict[tuple[int, int], str]:
    verses: dict[tuple[int, int], list[str]] = {}
    for line in GITA_PATH.read_text(encoding="utf-8").splitlines():
        match = GITA_LINE_RE.match(line)
        if match:
            locus = int(match.group(2)), int(match.group(3))
            verses.setdefault(locus, []).append(match.group(1).strip())
    result = {locus: " ".join(lines) for locus, lines in verses.items()}
    if len(result) != 700:
        raise ValueError(f"expected 700 Gītā verses, found {len(result)}")
    return result


def similarity(left: str, right: str) -> float:
    return difflib.SequenceMatcher(None, compact_key(left), compact_key(right), autojunk=False).ratio()


def best_window(query: str, verse: str) -> tuple[float, str]:
    words = verse.split()
    query_length = max(1, len(compact_key(query)))
    best = (0.0, 0.0, "")
    for start in range(len(words)):
        for end in range(start + 1, len(words) + 1):
            candidate = " ".join(words[start:end])
            candidate_length = len(compact_key(candidate))
            length_ratio = min(query_length, candidate_length) / max(query_length, candidate_length)
            if candidate_length > query_length * 1.45:
                break
            if length_ratio < 0.60:
                continue
            raw_score = similarity(query, candidate)
            objective = raw_score * (length_ratio ** 0.5)
            best = max(best, (objective, raw_score, candidate))
    return best[1], best[2]


def choose_match(
    printed_iast: str,
    printed_loci: list[tuple[int, int]],
    gita: dict[tuple[int, int], str],
) -> tuple[float, tuple[int, int], str] | None:
    stated = max(
        ((best_window(printed_iast, gita.get(locus, ""))[0], locus,
          best_window(printed_iast, gita.get(locus, ""))[1]) for locus in printed_loci),
        default=(0.0, (0, 0), ""),
    )
    best = stated
    if stated[0] < 0.78:
        best = max((best_window(printed_iast, verse)[0], locus, best_window(printed_iast, verse)[1])
                   for locus, verse in gita.items())
    if best[0] < 0.80:
        return None
    if best[1] not in printed_loci and len(compact_key(printed_iast)) < 15:
        return None
    return best


def english_quotes(paragraph: str) -> list[tuple[int, int, str]]:
    found = []
    for match in re.finditer(r'[“"]([^”"\n]{8,500})[”"]', paragraph):
        value = match.group(1).strip()
        if re.search(r"[\u0900-\u097f]", value):
            continue
        tokens = re.findall(r"[A-Za-z]+", value.lower())
        if len(tokens) < 2:
            continue
        hint_count = sum(token in ENGLISH_HINTS for token in tokens)
        if hint_count < 1 and not re.search(r"\b(?:Lord|Self|Supreme|Truth|Light|Peace|Form|Consciousness)\b", value):
            continue
        found.append((match.start(1), match.end(1), value))
    return found


def chinmayananda_translation(paragraphs: list[str], paragraph_index: int, source_start: int, source_end: int) -> str | None:
    paragraph = paragraphs[paragraph_index]
    candidates: list[tuple[float, str]] = []
    for start, end, value in english_quotes(paragraph):
        if start >= source_end:
            score = 1000 - (start - source_end)
        elif end <= source_start:
            score = 900 - (source_start - end)
        else:
            continue
        candidates.append((score, value))
    if candidates:
        return max(candidates)[1]

    if paragraph_index > 0:
        previous = paragraphs[paragraph_index - 1]
        previous_quotes = english_quotes(previous)
        if "Gītā" in previous and previous_quotes:
            return previous_quotes[-1][2]
    if paragraph_index + 1 < len(paragraphs):
        following = paragraphs[paragraph_index + 1]
        following_quotes = english_quotes(following)
        if following_quotes and following_quotes[0][0] < 40:
            return following_quotes[0][2]
    return None


def build_quotes(
    commentary: dict,
    gita: dict[tuple[int, int], str],
    bindings: list[dict],
) -> list[dict]:
    quotes = []
    for row in commentary["names"]:
        paragraphs = row["commentary"].split("\n\n")
        for paragraph_index, paragraph in enumerate(paragraphs):
            printed_loci = [parse_locus(match) for match in REF_RE.finditer(paragraph)]
            nearby = " ".join(paragraphs[max(0, paragraph_index - 1):paragraph_index + 2])
            if not printed_loci and "Gītā" not in nearby:
                continue
            for span_index, match in enumerate(DEVA_RE.finditer(paragraph)):
                printed_devanagari = " ".join(match.group().split()).strip(" -–—(),;:")
                if len(re.sub(r"\s", "", printed_devanagari)) < 2:
                    continue
                printed_iast = transliterate(printed_devanagari, sanscript.DEVANAGARI, sanscript.IAST)
                if row["number"] == 129 and paragraph_index == 0 and span_index == 0:
                    canonical_iast = "avyakto 'yam acintyo 'yam avikāryo 'yam ucyate"
                    quote_id = "name-129-paragraph-0-span-0"
                    quotes.append({
                        "id": quote_id, "name_number": 129, "paragraph_index": 0,
                        "source_start": match.start(), "source_end": match.end(),
                        "printed_devanagari": printed_devanagari, "printed_iast": printed_iast,
                        "printed_loci": ["Gītā 2.25"], "canonical_locus": "Gītā 2.25",
                        "canonical_devanagari": transliterate(canonical_iast, sanscript.IAST, sanscript.DEVANAGARI),
                        "canonical_iast": canonical_iast, "match_score": 1.0,
                        "match_basis": "scan-and-critical-witness-repair",
                        "textual_notes": [
                            "The improved OCR duplicated the final phrase repeatedly. The displayed line is restored "
                            "from the printed locus and the local critical Gītā witness."
                        ],
                        "analysis_ref": "2.25", "analysis_status": "linked-reviewed-corpus",
                        "chinmayananda_translation": None,
                    })
                    continue
                if row["number"] == 275 and paragraph_index == 2 and span_index == 0:
                    composite = (
                        ((7, 11), "balaṃ balavatāṃ cāhaṃ", "बलं बलवतामस्मि"),
                        ((10, 36), "tejas tejasvinām aham", "तेजस्तेजस्विनामहम्"),
                    )
                    for piece_index, (canonical_locus, canonical_iast, printed_piece) in enumerate(composite):
                        quote_id = f"name-275-paragraph-2-span-0-piece-{piece_index}"
                        quotes.append({
                            "id": quote_id,
                            "name_number": 275,
                            "paragraph_index": paragraph_index,
                            "source_start": match.start(),
                            "source_end": match.end(),
                            "printed_devanagari": printed_piece,
                            "printed_iast": transliterate(printed_piece, sanscript.DEVANAGARI, sanscript.IAST),
                            "printed_loci": [locus_text(locus) for locus in printed_loci],
                            "canonical_locus": locus_text(canonical_locus),
                            "canonical_devanagari": transliterate(canonical_iast, sanscript.IAST, sanscript.DEVANAGARI),
                            "canonical_iast": canonical_iast,
                            "match_score": round(similarity(transliterate(printed_piece, sanscript.DEVANAGARI, sanscript.IAST), canonical_iast), 4),
                            "match_basis": "manual-composite-adjudication",
                            "textual_notes": [
                                "The printed footnote combines two Gītā clauses under its Gītā 10.36 label. "
                                "This clause is aligned separately so neither source is misrepresented."
                            ],
                            "analysis_ref": f"{canonical_locus[0]}.{canonical_locus[1]}",
                            "analysis_status": "linked-reviewed-corpus",
                            "chinmayananda_translation": None,
                        })
                    continue
                selected = choose_match(printed_iast, printed_loci, gita)
                if not selected:
                    continue
                match_score, canonical_locus, canonical_iast = selected
                canonical_devanagari = transliterate(canonical_iast, sanscript.IAST, sanscript.DEVANAGARI)
                notes = []
                if canonical_locus not in printed_loci:
                    if printed_loci:
                        notes.append(
                            f"Printed as {', '.join(locus_text(locus) for locus in printed_loci)}; "
                            f"the quoted words align with the critical-edition locus {locus_text(canonical_locus)}."
                        )
                    else:
                        notes.append(
                            f"The printed entry gives no exact Gītā locus; the quoted words align with the "
                            f"critical-edition locus {locus_text(canonical_locus)}."
                        )
                if compact_key(printed_iast) != compact_key(canonical_iast):
                    notes.append(
                        "The source-script line is normalized from the printed/OCR reading against the local "
                        "critical witness; the printed form remains recorded in this quote entry."
                    )
                quote_id = f"name-{row['number']}-paragraph-{paragraph_index}-span-{span_index}"
                quotes.append({
                    "id": quote_id,
                    "name_number": row["number"],
                    "paragraph_index": paragraph_index,
                    "source_start": match.start(),
                    "source_end": match.end(),
                    "printed_devanagari": printed_devanagari,
                    "printed_iast": printed_iast,
                    "printed_loci": [locus_text(locus) for locus in printed_loci],
                    "canonical_locus": locus_text(canonical_locus),
                    "canonical_devanagari": canonical_devanagari,
                    "canonical_iast": canonical_iast,
                    "match_score": round(match_score, 4),
                    "match_basis": "critical-witness-fuzzy-replay",
                    "textual_notes": notes,
                    "analysis_ref": f"{canonical_locus[0]}.{canonical_locus[1]}",
                    "analysis_status": "linked-reviewed-corpus",
                    "chinmayananda_translation": None,
                })
    quotes.sort(key=lambda quote: (quote["name_number"], quote["paragraph_index"], quote["source_start"]))
    return bind_quotes(quotes, bindings, commentary)


def fetch_analysis(locus: tuple[int, int], expected_iast: str) -> tuple[str, dict]:
    candidates = []
    for verse in (locus[1], locus[1] + 1, locus[1] - 1):
        if verse < 1:
            continue
        url = SUTRAKRIT_URL.format(chapter=locus[0], verse=verse)
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                body = response.read()
        except Exception:
            continue
        payload = json.loads(body)
        candidates.append((similarity(payload["mūla"]["iast"], expected_iast), url, body, payload))
    if not candidates:
        raise ValueError(f"Sūtrakṛt has no reachable analysis near {locus_text(locus)}")
    witness_score, url, body, payload = max(candidates, key=lambda item: item[0])
    if witness_score < 0.90:
        raise ValueError(f"Sūtrakṛt has no mūla replay near {locus_text(locus)}; best={witness_score:.3f}")
    record = {
        "verse_id": f"{locus[0]}.{locus[1]}",
        "api_verse_id": payload["verse_id"],
        "mula": payload["mūla"],
        "word_by_word": payload.get("word_by_word", []),
        "audit": {
            "word_by_word_parser": payload.get("audit_trail", {}).get("word_by_word_parser"),
            "corpus_provenance": payload.get("audit_trail", {}).get("corpus_provenance"),
            "response_sha256": hashlib.sha256(body).hexdigest(),
            "url": url,
            "local_bori_replay_score": round(witness_score, 4),
        },
    }
    return f"{locus[0]}.{locus[1]}", record


def refresh_analysis_packet(loci: set[tuple[int, int]], gita: dict[tuple[int, int], str]) -> dict:
    records = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(fetch_analysis, locus, gita[locus]) for locus in sorted(loci)]
        for future in concurrent.futures.as_completed(futures):
            key, record = future.result()
            records[key] = record
    return {
        "schema_version": 1,
        "source": {
            "title": "Sūtrakṛt-Gītā selected-verse word analysis",
            "base_url": "https://gita.ekrasworks.com/api/v1/verse/",
            "license": "CC-BY 4.0",
            "attribution": "Gaurav Rastogi, Sūtrakṛt-Gītā: A Substrate-Rendered Edition of the Bhagavad-Gītā (2026)",
            "retrieved": "2026-08-28",
            "use_limit": "Quarantined computational comparison only; never a source for public morphology, derivation, or gloss.",
        },
        "verses": {key: records[key] for key in sorted(records, key=lambda value: tuple(map(int, value.split("."))))},
    }


def validate(quotes: list[dict], analysis_packet: dict | None) -> dict:
    ids = [quote["id"] for quote in quotes]
    if len(ids) != len(set(ids)):
        raise ValueError("quote ids are not unique")
    if any(not 1 <= quote["name_number"] <= 1000 for quote in quotes):
        raise ValueError("quote registry contains an invalid name number")
    if any(quote["match_score"] < 0.80 and quote.get("match_basis") != "manual-composite-adjudication"
           for quote in quotes):
        raise ValueError("quote registry contains a weak critical-witness match")
    refs = {quote["analysis_ref"] for quote in quotes}
    if analysis_packet is not None and refs - set(analysis_packet.get("verses", {})):
        raise ValueError(f"word-analysis packet lacks loci: {sorted(refs - set(analysis_packet.get('verses', {})))}")
    return {
        "quotes": len(quotes),
        "names_with_quotes": len({quote["name_number"] for quote in quotes}),
        "unique_gita_loci": len(refs),
        "printed_locus_corrections": sum(bool(quote["textual_notes"] and quote["canonical_locus"] not in quote["printed_loci"])
                                               for quote in quotes),
        "pending_word_audit": sum(quote["analysis_status"] == "pending-word-audit" for quote in quotes),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh-analysis", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    commentary = json.loads(COMMENTARY_PATH.read_text(encoding="utf-8"))
    gita = load_gita()
    quotes = build_quotes(commentary, gita, load_quote_bindings())
    loci = {tuple(map(int, quote["analysis_ref"].split("."))) for quote in quotes}

    if args.refresh_analysis:
        packet = refresh_analysis_packet(loci, gita)
        ANALYSIS_PACKET_PATH.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        packet = json.loads(ANALYSIS_PACKET_PATH.read_text(encoding="utf-8")) if ANALYSIS_PACKET_PATH.exists() else None

    payload = {
        "schema_version": 1,
        "work": "Swami Chinmayananda, Thousand Ways to the Transcendental",
        "source_commentary": {
            "path": str(COMMENTARY_PATH.relative_to(ROOT)),
            "scope": "numbered Full commentary fields only",
            "sha256": commentary_quote_source_sha256(commentary),
        },
        "critical_gita": {"path": str(GITA_PATH.relative_to(ROOT)), "sha256": sha256(GITA_PATH)},
        "quotes": quotes,
    }
    report = validate(quotes, packet)
    if not args.check:
        OUTPUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
