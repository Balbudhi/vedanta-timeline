#!/usr/bin/env python3
"""Session record -> gita-producer-v2 shard for scripts/build_gita_chapter_reader.py (DESIGN v2 §8;
AUDIT_DOWNSTREAM §4.2). The builder fails closed; this converter supplies what the session knows, exactly, and
leaves out what it does not know, so the builder names each gap instead of a guess passing.

    python3 publish_session.py RUN CHAPTER [--out DIR]     one producer-AA-BB.json per committed passage

Specification
-------------
convert(record, chapter, *, grammar=None, packet=None, policy_path=None) -> shard
  record: a committed session record (session.Passage.record: prepared, m1, m2a, final, cited_senses, evidence,
  usage_flags; published_check {secondaries_consulted, deviations} once the chapter-end check exists).
  grammar(locus) -> the grammar-store record; packet(locus) -> the verse packet (iast, devanagari, speaker, meter).
  Refuses (PublishError) a record that is not committed or has no final lines, or whose verse's words in the
  grammar store no longer match the words the run prepared.
  Per verse: locus, speaker, meter, iast, devanagari (the packet's, verbatim); english = the final primary slotted
  line; sense = M1's construal; grammar = {karakaSummary from M1's relations}; forks = the prepared forks with M1's
  choice (construals = the options with their grammar basis; followed = the first chosen option; reason class:
  1 grammar, 2 the text's usage, 3 kośa, by the layer of M1's first evidence id; a fork M1 resolved as both is
  class 4 when one line holds both, class 5 with the second line as display when a second line carries it);
  deviations and secondaries_consulted from published_check ([] when absent: the builder then refuses, rightly).
  Per word (a card for every grammar word, in order): i, iast (the pada), deva, gloss (its slot's English, else
  M1's first sense), stem, parts, affix and morph (the grammar analysis), karaka (M1's relation), word_class,
  root / root_id / rootGloss (the Dhātupāṭha record, dhatupatha.json), compound {type, vigraha, members} (type and
  vigraha only as the grammar record gives them), sandhi (BORI token vs padas), evidence (the Dhātupāṭha record
  and each derivation step's sūtra at its Aṣṭādhyāyī line), term/terms (the policy rows the builder's detector
  finds, with the sense the session's owner-row check used), wording {sense_description, candidates, chosen,
  joycean?} from the decision (each English sense cited at the dictionary line define reads), meaning {lines:
  M1's active senses by layer with their works, names_by and root image as synthesis; rendering = the slot}.
shard_name(record) -> 'producer-AA-BB.json'.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import checks as C  # noqa: E402
import contracts as K  # noqa: E402
import session as SS  # noqa: E402

ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import build_gita_chapter_reader as B  # noqa: E402

GRAMMAR = ROOT / "internal/gita_pipeline/sources/grammar/verses"
PACKETS = ROOT / "internal/gita_pipeline/packets/verses"
PRONOUNS = frozenset("asmad yuṣmad mad tvad tad yad etad idam adas kim bhavat".split())
LAYER_CAT = {"grammar": "formation", "morphemes": "formation", "lexical": "lexical", "usage": "usage"}
VIB = {"prathamā": "nom.", "dvitīyā": "acc.", "tṛtīyā": "instr.", "caturthī": "dat.", "pañcamī": "abl.",
       "ṣaṣṭhī": "gen.", "saptamī": "loc.", "sambodhana": "voc."}
VAC = {"ekavacana": "sg.", "dvivacana": "du.", "bahuvacana": "pl."}
LIN = {"puṃliṅga": "masc.", "strīliṅga": "fem.", "napuṃsakaliṅga": "neut."}


class PublishError(Exception):
    pass


def _load(d: Path, locus: str) -> dict:
    return json.loads((d / f"{locus}.json").read_text(encoding="utf-8"))


def shard_name(record: dict) -> str:
    a, b = (int(x.split(".")[1]) for x in (record["loci"][0], record["loci"][-1]))
    return f"producer-{a:02d}-{b:02d}.json"


def deva(iast: str) -> str:
    tr = B._translit()
    if tr is None:
        raise PublishError("indic_transliteration is required for the Devanāgarī of each card")
    return tr.transliterate(unicodedata.normalize("NFC", iast), tr.IAST, tr.DEVANAGARI)


# ------------------------------------------------------------------ English citations as define reads them
def define_locus(sense_id: str) -> str | None:
    """The english.db locus of a cited sense ('wiktionary:yoke/verb#6'): the row whose text is the sense's text
    (english_facts.resolve_sense), which is what the builder's define check reads."""
    ef = SS.load_source("english_facts")
    info = ef.resolve_sense(sense_id)
    m = re.match(r"^(\w+):(.+?)/", sense_id or "")
    if not info or not m:
        return None
    con = sqlite3.connect(f"file:{ef.ENGLISH_DB}?mode=ro", uri=True)
    try:
        rows = con.execute("select definition, locus from defs where hw=? and source=? and kind='sense' order by id",
                           (m.group(2), m.group(1))).fetchall()
    finally:
        con.close()
    want = re.sub(r"\s+", " ", info["text"]).strip()
    for text, locus in rows:
        if re.sub(r"\s+", " ", re.sub(r"\s*\[under: [^\]]*\]\s*$", "", text or "")).strip() == want:
            return locus
    return None


def _source(sense_id: str) -> str:
    return (sense_id or "").split(":")[0]


# ------------------------------------------------------------------ per word
def _analysis(gw: dict, chosen_options: list[int]) -> dict:
    if isinstance(gw.get("analysis"), dict):
        return gw["analysis"]
    opts = [o for o in gw.get("forks") or [] if isinstance(o, dict)]
    k = chosen_options[0] if chosen_options else 0
    return (opts[k].get("analysis") if k < len(opts) else {}) or {}


def affix_text(a: dict) -> str:
    bits = []
    if a.get("avyaya") or a.get("kind") == "avyaya":
        bits.append("avyaya")
    k = a.get("krt")
    if k:
        bits.append(f"{k.get('name') if isinstance(k, dict) else k} (kṛt)")
    t = a.get("taddhita")
    if t:
        bits.append(f"{t.get('name') if isinstance(t, dict) else t} (taddhita)")
    if a.get("lakara"):
        bits.append(f"{a['lakara']} (tiṅ)")
    if a.get("vibhakti"):
        bits.append(" ".join(x for x in (a.get("vibhakti"), a.get("vacana")) if x) + " (sup)")
    return "; ".join(bits)


def morph_text(a: dict) -> str:
    if a.get("kind") == "tinanta":
        return " ".join(str(x) for x in (a.get("lakara"), a.get("purusha"), a.get("vacana"), a.get("pada"),
                                         a.get("prayoga")) if x)
    s = " ".join(x for x in (VIB.get(a.get("vibhakti")), VAC.get(a.get("vacana")), LIN.get(a.get("linga"))) if x)
    k = a.get("krt")
    if k:
        s += f" ({k.get('name') if isinstance(k, dict) else k} participle or derivative)" if s else \
            f"{k.get('name') if isinstance(k, dict) else k} form"
    return s or ("indeclinable" if a.get("avyaya") or a.get("kind") == "avyaya" else (a.get("kind") or ""))


_SOURCES = []


def dhatu_record(dp: str):
    """(dhatupatha.json id, its record | None) for a Dhātupāṭha number '07.0007' -> '1070007'."""
    if not _SOURCES:
        _SOURCES.append(B.Sources(B.ROOT, B.PRAKRIYA))
    rid = "1" + dp.replace(".", "")
    return rid, _SOURCES[0].dhatu(rid)


def root_fields(a: dict) -> tuple[dict, list[dict]]:
    r = a.get("root") if isinstance(a.get("root"), dict) else None
    if not r or not r.get("dp"):
        return {}, []
    rid, rec = dhatu_record(r["dp"])
    if rec is None:
        return {}, []
    gname = B.gana_name(rec["gana"])
    root = r.get("root") or SS.plain_root(r) or ""
    artha = r.get("artha") or ""
    out = {"root": f"√{root} ({gname}, {rec['gana']}{rec['pada']}, '{artha}')", "root_id": f"dhatupatha.json#{rid}",
           "rootGloss": f"√{root}: {artha}"}
    ev = [{"claim": f"√{root} {gname} {rec['gana']}{rec['pada']} '{artha}'",
           "locus": f"sources/raw/panini/lexica/dhatupatha.json#{rid}",
           "quote": f"{rec['aupadeshik']} {rec['gana']} {gname} {rec['pada']} {rec['artha']}", "kind": "dhatupatha"}]
    return out, ev


def sutra_evidence(gw: dict) -> list[dict]:
    out, seen = [], set()
    for st in (gw.get("decode") or {}).get("steps") or []:
        if st.get("sutra") in seen or not st.get("ashtadhyayi") or not st.get("text"):
            continue
        seen.add(st["sutra"])
        out.append({"claim": f"{st['sutra']}: {st.get('result') or st['text']}", "locus": st["ashtadhyayi"],
                    "quote": st["text"], "sutra": st["sutra"], "kind": "sutra"})
    return out


def _slot_map(slotted: str | None) -> dict:
    return {int(m.group(1)): m.group(2) for m in K.SLOT.finditer(slotted or "")}


def meaning_lines(m1w: list[dict], evidence: dict) -> list[dict]:
    lines = []
    for w in m1w:
        for s in w["active_senses"]:
            ids = s.get("evidence_ids") or []
            layer = next(((evidence.get(i) or {}).get("layer") for i in ids if evidence.get(i)), None)
            cat = LAYER_CAT.get(layer, "synthesis")
            works = [x for i in ids for x in (evidence.get(i) or {}).get("works") or []]
            line = {"cat": cat, "text": s["text"]}
            if cat in B.MEANING_ATTRIBUTED:
                if not works:
                    line["cat"] = "synthesis"
                else:
                    line["who"] = ", ".join(dict.fromkeys(works))
            elif works:
                line["who"] = ", ".join(dict.fromkeys(works))
            lines.append(line)
        if w.get("names_by"):
            lines.append({"cat": "synthesis", "text": w["names_by"]})
        if w.get("root_image"):
            lines.append({"cat": "synthesis", "text": w["root_image"]})
    seen, out = set(), []
    for ln in sorted(lines, key=lambda x: B.MEANING_CATS.index(x["cat"])):
        if (ln["cat"], ln["text"]) not in seen:
            seen.add((ln["cat"], ln["text"]))
            out.append(ln)
    return out[:B.MEANING_MAX_LINES]


def wording(d: dict, m1_text: str, m2a_word: dict | None, cited: dict) -> dict:
    cands, missing = [], []

    def cite(word, sid):
        loc = define_locus(sid) if sid else None
        if loc is None:
            missing.append(sid or word)
            return None
        return {"word": word, "source": _source(sid), "locus": loc,
                "sense": (cited.get(sid) or {}).get("text")}

    if d["how"] == "translate" and d.get("sense_cited"):
        c = cite(d["english"], d["sense_cited"])
        if c:
            cands.append({**c, "chosen": True})
    for x in d.get("candidates_checked") or []:
        for sid in x.get("cites") or [None]:
            c = cite(x["word"], sid)
            if c:
                cands.append({**c, "lacks": x.get("sense_lacking") or x.get("wrong_sense_brought")})
                break
    out = {"sense_description": m1_text, "candidates": cands, "chosen": d["english"], "why": d.get("why")}
    if d["how"] == "form":
        parts = next((f["parts"] for f in (m2a_word or {}).get("formations") or [] if f["form"] == d["english"]), [])
        out["joycean"] = {"formation": d["english"], "parts": parts, "relation": d.get("why"),
                          "paraphrase": m1_text,
                          "why_no_attested_word": "; ".join(f"{x['word']}: {x.get('sense_lacking') or x.get('wrong_sense_brought')}"
                                                            for x in d.get("candidates_checked") or [])}
    if missing:
        out["uncited"] = missing
    return out


def _policy_of(pol, t: dict):
    s = pol.sense(t.get("lemma"), t.get("sense"))
    return s.policy if s else None


def convert(record: dict, chapter: int, *, grammar=None, packet=None, policy_path=None) -> dict:
    if record.get("status") != "committed" or not (record.get("final") or {}).get("verses"):
        raise PublishError(f"{record.get('passage_id')}: only a committed passage with final lines is published "
                           f"(status {record.get('status')!r})")
    grammar = grammar or (lambda loc: _load(GRAMMAR, loc))
    packet = packet or (lambda loc: _load(PACKETS, loc))
    pol = B.load_policy(Path(policy_path) if policy_path else B.ROOT / "data/glossary/term_policy.json")
    owner = C.owner_rows(pol.raw)
    m1 = record["m1"]
    evidence = record.get("evidence") or {}
    cited = record.get("cited_senses") or {}
    m2a = {K.ref_str(K.ref_key(w["ref"])): w for w in (record.get("m2a") or {}).get("words") or []}
    prepared = {v["locus"]: v for v in record["prepared"]["verses"]}
    chosen = {f["fork_id"]: f for f in m1.get("forks") or []}
    pub = record.get("published_check") or {}
    verses = []
    for fv in record["final"]["verses"]:
        loc = fv["locus"]
        pv, gr, pk = prepared[loc], grammar(loc), packet(loc)
        slots = _slot_map(fv["slotted"])
        second = fv.get("second") if isinstance(fv.get("second"), dict) else None
        gov = {}
        for g in C.governing(pv, owner, record["prepared"].get("row_roots") or {}):
            if g["via"] != "same_root":
                gov.setdefault(g["word_i"], []).append(g)
        rel = {K.ref_str(K.ref_key(x["ref"])): x for v in m1["verses"] if v["locus"] == loc for x in v["relations"]}
        gws = sorted(gr["words"], key=lambda x: x["i"])
        if [x["pada"] for x in gws] != [w["pada"] for w in pv["words"]]:
            raise PublishError(f"{loc}: the grammar store's words differ from the run's prepared words; re-run the "
                               f"passage before publishing it")
        cards = []
        for gw, w in zip(gws, pv["words"]):
            i = w["ref"]["i"]
            mine = [x for x in m1["words"] if x["ref"]["locus"] == loc and x["ref"]["i"] == i]
            whole = [x for x in mine if not x["ref"]["member_path"]]
            m1_text = "; ".join(s["text"] for x in (whole or mine) for s in x["active_senses"])
            fk = chosen.get(f"{loc}#{i}")
            opt_ix = [int(o.rsplit(":", 1)[1]) for o in (fk or {}).get("chosen_option_ids") or []]
            a = _analysis(gw, opt_ix)
            dec = next((x for x in fv["decisions"] if x["ref"]["i"] == i and not x["ref"]["member_path"]), None)
            gloss = slots.get(i) or (mine[0]["active_senses"][0]["text"] if mine and mine[0]["active_senses"] else None) \
                or w.get("stem") or w["pada"]
            card = {"i": i, "iast": gw["pada"], "deva": deva(gw["pada"]), "gloss": gloss, "stem": w.get("stem")}
            comp = gw.get("compound") if isinstance(gw.get("compound"), dict) else None
            mem = [m["stem"] for m in w.get("members") or []] or [m.get("stem") for m in (comp or {}).get("members") or []]
            if mem:
                card["parts"] = [{"form": m, "gloss": next((x["span"] for x in fv["decisions"] if x["ref"]["i"] == i
                                                            and x["ref"]["member_path"] == [k]), None) or gloss}
                                 for k, m in enumerate(mem)]
                card["compound"] = {"type": comp.get("type") if comp else None, "vigraha": (comp or {}).get("vigraha"),
                                    "members": mem}
            else:
                card["parts"] = [{"form": w.get("stem") or gw["pada"], "gloss": gloss}]
            card["affix"] = affix_text(a)
            card["morph"] = morph_text(a)
            r = rel.get(K.ref_str(K.ref_key(w["ref"])))
            if r:
                card["karaka"] = r["relation"] + (f" of word {r['head']['i']}" if r.get("head") else "")
            names = any(x.get("names_by") for x in mine) or "name" in (record.get("usage_flags") or {}).get(
                K.ref_str(K.ref_key(w["ref"])), [])
            card["word_class"] = ("pronoun" if w.get("stem") in PRONOUNS else "particle") if w.get("closed") else \
                ("name" if names else "content")
            rf, rev = root_fields(a)
            card.update(rf)
            ev = rev + sutra_evidence(gw)
            if ev:
                card["evidence"] = ev
            tok = (gr.get("split") or {}).get("tokens") or []
            if isinstance(gw.get("bori_token"), int) and gw["bori_token"] < len(tok):
                t = tok[gw["bori_token"]]
                if t.get("bori") and t.get("padas") and [t["bori"]] != t["padas"]:
                    card["sandhi"] = f"{' + '.join(t['padas'])} → {t['bori']}"
            rows = pol.regex_rows(card)
            if rows:
                senses = {g["row"]["key"]: g["row"]["sense_id"] for g in gov.get(i, [])}
                terms = [{"lemma": k, "sense": senses.get(k) or next(iter(pol.rows[k].senses))} for k in rows]
                card["term"], card["terms"] = terms[0], terms
            if dec and card["word_class"] == "content" and not (dec["how"] == "keep" and any(
                    _policy_of(pol, t) == "preserve" for t in card.get("terms") or [])):
                card["wording"] = wording(dec, m1_text, m2a.get(K.ref_str(K.ref_key(w["ref"]))), cited)
            preserved = any(_policy_of(pol, t) == "preserve" for t in card.get("terms") or [])
            if (card.get("root") or card.get("compound") or preserved) and card["word_class"] not in ("particle", "pronoun", "name") \
                    or (mine and card["word_class"] == "content"):
                lines = meaning_lines(mine, evidence)
                if lines:
                    card["meaning"] = {"lines": lines, **({"rendering": slots[i]} if slots.get(i) else {})}
            card["translatable"] = card["word_class"] != "particle" or i in slots
            cards.append(card)
        forks = []
        for f in pv["forks"]:
            c = chosen.get(f["fork_id"])
            if not c:
                continue
            ids = [o["option_id"] for o in f["options"]]
            first = c["chosen_option_ids"][0]
            layer = next(((evidence.get(e) or {}).get("layer") for e in c.get("evidence_ids") or [] if evidence.get(e)),
                         None)
            if len(c["chosen_option_ids"]) >= 2:
                on_second = bool(second) and f["fork_id"] in (second.get("fork_ids") or [])
                cls, open_ = (5, True) if on_second else (4, False)
            else:
                cls, open_ = {"grammar": 1, "morphemes": 1, "usage": 2, "lexical": 3}.get(layer), False
            fork = {"at": f"{f['ref']['i']}: {pv['words'][f['ref']['i']]['pada']}", "words": [f["ref"]["i"]],
                    "construals": [{"reading": o.get("reading") or o["option_id"],
                                    "grammar_basis": SS.grammar_line(o.get("analysis")) or (o.get("reading") or "")}
                                   for o in f["options"]],
                    "followed": ids.index(first), "reason_class": cls, "open": open_, "reason": c["warrant"]}
            if open_:
                fork["display"] = second["line"]
            forks.append(fork)
        rels = [x for v in m1["verses"] if v["locus"] == loc for x in v["relations"]]
        summary = "; ".join(f"{pv['words'][x['ref']['i']]['pada']}: {x['relation']}"
                            + (f" of {pv['words'][x['head']['i']]['pada']}" if x.get("head") else "") for x in rels)
        construal = next((v["construal"] for v in m1["verses"] if v["locus"] == loc), "")
        verses.append({"locus": loc, "speaker": pk.get("speaker"), "meter": (pk.get("meter") or {}).get("name"),
                       "iast": pk["iast"], "devanagari": pk["devanagari"], "sense": construal,
                       "english": fv["slotted"], "words": cards, "grammar": {"karakaSummary": summary or construal},
                       "forks": forks, "deviations": list((pub.get("deviations") or {}).get(loc, [])
                                                         if isinstance(pub.get("deviations"), dict) else []),
                       "secondaries_consulted": list(pub.get("secondaries_consulted") or [])})
    a, b = (int(x.split(".")[1]) for x in (record["loci"][0], record["loci"][-1]))
    return {"schema_version": B.PRODUCER_SCHEMA, "chapter": chapter, "range": f"{a}-{b}",
            "packet_path": f"internal/sanskrit_reviews/gita/ch{chapter}/packet.json", "policy_sha256": pol.sha256,
            "source": {"run": record.get("run"), "passage": record["passage_id"],
                       "record_sha256": K.sha256(record)}, "verses": verses,
            "fallback_count": 0}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("chapter", type=int)
    ap.add_argument("--out", type=Path, default=None, help="default: internal/sanskrit_reviews/gita/chN/")
    a = ap.parse_args(argv)
    out = a.out or ROOT / f"internal/sanskrit_reviews/gita/ch{a.chapter}"
    out.mkdir(parents=True, exist_ok=True)
    done = []
    for f in sorted((SS.RUNS / a.run / "passages").glob("*/record.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        if r["loci"][0].split(".")[0] != str(a.chapter):
            continue
        try:
            sh = convert(r, a.chapter)
        except PublishError as e:
            print("skipped:", e)
            continue
        p = out / shard_name(r)
        p.write_text(json.dumps(sh, ensure_ascii=False, indent=1), encoding="utf-8")
        done.append(str(p))
    print(json.dumps({"written": done}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
