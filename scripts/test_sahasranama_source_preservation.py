#!/usr/bin/env python3
"""Regressions for scan corrections and lossless author-translation placement."""

import json
from pathlib import Path

from build_vishnu_sahasranama_reader import translated_ascii_occurrences, translation_replay_key
from validate_vishnu_name_analysis_review import has_verbal_root_claim

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = json.loads((ROOT / "gita/vishnu-sahasranama/chinmayananda.json").read_text())
    names = {n["number"]: n["commentary"] for n in source["names"]}
    assert "भूतान्तरात्मा" in names[8] and "भृतान्तरात्मा" not in names[8]
    assert "सुखं…" in names[107] and "शाश्वतं नेतरेषाम्" not in names[107]
    assert "\n\nरूपं To visualize" not in names[107]
    assert "भान्तमनुभाति" in names[619] and "भान्तमनभाति" not in names[619]
    assert "सूर्यः" in names[776] and "सुर्यः" not in names[776]
    for form in ("बहुभिर्यो", "शृण्वन्तोऽपि", "बहवो", "कुशलानुशिष्टः"):
        assert form in names[895]
    # Source layers retain genuinely printed readings, even when normalized
    # display analysis uses a documented correction or a different witness.
    assert "सुविज्ञेय" in names[403]
    assert "निहितं" in names[836]
    assert not has_verbal_root_claim("having its root above and branches below")
    assert not has_verbal_root_claim("He is the undecaying root of all things.")
    assert has_verbal_root_claim("The word comes from the Sanskrit root √bhū.")
    assert has_verbal_root_claim("He is the undecaying root of all things. The Sanskrit root √bhū means to be.")
    assert translation_replay_key('“a fragment…”') != translation_replay_key('a fragment')
    assert translation_replay_key('a… fragment') != translation_replay_key('a fragment…')
    assert translation_replay_key('“a fragment...”') == translation_replay_key('a fragment…')

    reader = json.loads((ROOT / "gita/vishnu-sahasranama/reader-details.json").read_text())
    entries = {n["number"]: n for n in reader["names"]}
    note = next(b for b in entries[555]["chinmayananda"]["blocks"] if b.get("id") == "cm-vs-fn-p153-n01")
    gita = next(b for b in note["blocks"] if b.get("id") == "name-555-paragraph-1-span-0")
    katha = next(b for b in note["blocks"] if b.get("display_translation"))
    assert gita["english_source"] == "Swami Chinmayananda" and gita["display_english"]
    assert gita["english"] in names[555]
    assert katha["display_translation"]["text"] in names[555]
    assert katha["display_translation"]["source"] == "chinmayananda"
    assert not katha.get("site_literal")
    assert "".join(s["text"] for s in katha["display_source_segments"]) == katha["display_devanagari"]
    assert [s["word_indices"] for s in katha["display_source_segments"]] == [[0], [1], [2], [3], [4]]
    assert not any(gita["english"] in b.get("text", "") for b in note["blocks"])

    def walk(blocks):
        for block in blocks:
            yield block
            yield from walk(block.get("blocks", []))

    assert any("immovable…" in b.get("text", "")
               for b in walk(entries[946]["chinmayananda"]["blocks"]))

    mapped = []
    for number, entry in entries.items():
        for block in walk(entry["chinmayananda"]["blocks"]):
            if block.get("english_placement") != "standalone-author-translation":
                continue
            p = block["source_paragraph_index"]
            actual = translated_ascii_occurrences(number, p, names[number].split("\n\n")[p],
                                                  block["english"], block["english_slots"])
            assert actual == block["translation_occurrences"]
            mapped.extend(row["id"] for row in actual)
    assert len(mapped) == len(set(mapped)) == 8
    print(json.dumps({"source_repairs": 6, "author_translations_restored": 2,
                      "translation_occurrences_replayed": len(mapped),
                      "scope": "source/placement regressions, not full linguistic certification"}))


if __name__ == "__main__":
    main()
