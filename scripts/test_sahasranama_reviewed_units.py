#!/usr/bin/env python3
"""Positive replay and intentional-corruption tests for accepted unit compilation."""

import copy
import json
from pathlib import Path
import tempfile

from sahasranama_reviewed_units import (
    ROOT, MANIFEST, compile_unit, display_text, integrate, load_plan, target_identity, validate_integrations,
)


def rejected(action, reason):
    try:
        action()
    except (ValueError, KeyError):
        return
    raise AssertionError("accepted intentional corruption: " + reason)


def main():
    assert display_text({"kind":"prose", "text":"We read '", "display_text":"We read:"}) == "We read:"
    rejected(lambda: display_text({"kind":"prose", "text":"a part", "display_text":"apart"}),
             "punctuation normalization merges words")
    plan = load_plan()
    reader = json.loads((ROOT / "gita/vishnu-sahasranama/reader-details.json").read_text())
    names = reader["names"]
    result = validate_integrations(names, plan)
    assert result["unit_count"] == 5 and result["word_count"] == 31
    assert result["replacement_count"] == 3 and result["display_replacement_count"] == 2

    # The existing footnote output is a frozen compatibility surface. Its
    # accepted unit bytes must not shift while body support is added.
    for number, prepared_list in plan["by_name"].items():
        for prepared in prepared_list:
            for target in prepared["batch"]["targets"]:
                if target.get("container") == "body":
                    continue
                for part in target["parts"]:
                    if part["kind"] != "unit":
                        continue
                    actual = next(
                        block for name in names if name["number"] == number
                        for footnote_block in name["chinmayananda"]["blocks"]
                        if footnote_block.get("type") == "footnote"
                        for block in footnote_block["blocks"]
                        if block.get("type") == "sanskrit-unit" and block["id"] == part["unit_id"]
                    )
                    expected = compile_unit(
                        prepared["units"][part["unit_id"]], part, prepared["batch"], target["source_paragraph_index"]
                    )
                    assert json.dumps(actual, ensure_ascii=False, separators=(",", ":")) == json.dumps(
                        expected, ensure_ascii=False, separators=(",", ":")
                    )

    def footnote(items, number):
        entry = next(n for n in items if n["number"] == number)
        return next(b for b in entry["chinmayananda"]["blocks"] if b.get("reviewed_partitions"))

    wrong = copy.deepcopy(names)
    footnote(wrong, 403)["blocks"][0]["english"] += " invented meaning"
    rejected(lambda: validate_integrations(wrong, plan), "changed accepted English")
    wrong = copy.deepcopy(names)
    footnote(wrong, 403)["blocks"].reverse()
    rejected(lambda: validate_integrations(wrong, plan), "reordered citation and formula")
    wrong = copy.deepcopy(names)
    footnote(wrong, 836)["reviewed_partitions"][0]["parts"][-1]["text"] = ""
    rejected(lambda: validate_integrations(wrong, plan), "dropped attribution")
    wrong = copy.deepcopy(names)
    footnote(wrong, 836)["blocks"][0]["words"][7]["root"] = "invented root"
    rejected(lambda: validate_integrations(wrong, plan), "changed accepted root")
    wrong = copy.deepcopy(names)
    footnote(wrong, 403)["blocks"].pop()
    rejected(lambda: validate_integrations(wrong, plan), "omitted reviewed unit")

    config = json.loads(MANIFEST.read_text())
    with tempfile.TemporaryDirectory(prefix="vsn-reviewed-test-") as directory:
        path = Path(directory) / "manifest.json"
        corrupted = copy.deepcopy(config)
        corrupted["batches"][0]["producer"]["sha256"] = "0" * 64
        path.write_text(json.dumps(corrupted))
        rejected(lambda: load_plan(path), "stale producer receipt")
        corrupted = copy.deepcopy(config)
        corrupted["batches"][0]["targets"][0]["parts"][0]["text"] = "invented prose"
        path.write_text(json.dumps(corrupted))
        rejected(lambda: load_plan(path), "substantive text disguised as formatting")
        corrupted = copy.deepcopy(config)
        corrupted["batches"][0]["unit_ids"].reverse()
        path.write_text(json.dumps(corrupted))
        rejected(lambda: load_plan(path), "assignment/source order differs")

    # Replaying from the frozen old representation must produce the same
    # accepted unit content, without mutating the producer's source records.
    number = 403
    prepared = plan["by_name"][number][0]
    packet_path = ROOT / prepared["batch"]["packet"]["path"]
    packet = json.loads(packet_path.read_text())
    legacy = copy.deepcopy(packet["current_reader_name"]["chinmayananda"]["blocks"])
    before = copy.deepcopy(prepared["units"])
    integrate(number, prepared["source_commentary"], legacy, plan)
    assert prepared["units"] == before
    rejected(lambda: integrate(number, prepared["source_commentary"], legacy, plan), "duplicate integration")

    # Synthetic only: reuse the reviewed name-836 source paragraph and its
    # accepted unit; no text or semantic decision is invented for this test.
    prepared = copy.deepcopy(plan["by_name"][836][0])
    target = copy.deepcopy(prepared["batch"]["targets"][0])
    target.pop("footnote_id")
    target.update({"container": "body", "target_id": "synthetic-name-836-inline-quote"})
    source = prepared["source_commentary"]
    full_paragraph = " ".join(source.split("\n\n")[target["source_paragraph_index"]].split())
    assert full_paragraph == target["source_text"]
    target.update({"source_start": 0, "source_end": len(full_paragraph)})
    alternate = next(part for part in target["parts"] if part["kind"] == "alternate")
    alternate["kind"] = "prose"
    prepared["batch"]["targets"] = [target]
    body_plan = {
        "by_name": {836: [prepared]},
        "unit_ids": set(prepared["batch"]["unit_ids"]),
        "target_ids": {target_identity(836, target)},
    }
    packet = json.loads((ROOT / prepared["batch"]["packet"]["path"]).read_text())
    source_block = copy.deepcopy(next(
        block for footnote_block in packet["current_reader_name"]["chinmayananda"]["blocks"]
        if footnote_block.get("type") == "footnote"
        for block in footnote_block["blocks"]
        if block.get("source_paragraph_index") == target["source_paragraph_index"]
        and block.get("text") == target["source_text"]
    ))
    source_block.pop("display_devanagari", None)
    body_blocks = [source_block]
    integrate(836, source, body_blocks, body_plan)
    group = body_blocks[0]
    assert group["type"] == "reviewed-passage-group" and group["id"] == target["target_id"]
    prose = next(block for block in group["blocks"] if block.get("type") == "prose")
    assert prose["text"] == alternate["text"]
    for key, value in source_block.items():
        if key not in {"text", "inline_sanskrit"}:
            assert prose[key] == value
    assert [item["id"] for item in prose["inline_sanskrit"]] == [
        "name-836-paragraph-1-ascii-0", "name-836-paragraph-1-ascii-1",
    ]
    alternate_start = sum(len(part["text"]) for part in target["parts"][:3])
    assert [(item["start"], item["end"]) for item in prose["inline_sanskrit"]] == [
        (74 - alternate_start, 80 - alternate_start),
        (101 - alternate_start, 114 - alternate_start),
    ]
    synthetic_name = {"number": 836, "chinmayananda": {"commentary": source, "blocks": body_blocks}}
    body_result = validate_integrations([synthetic_name], body_plan)
    assert body_result["replacement_count"] == 1
    assert set(body_result["source_occurrence_ids"]) == {
        "name-836-paragraph-1-span-0",
        "name-836-paragraph-1-iast-13",
    }

    wrong = [copy.deepcopy(source_block), copy.deepcopy(source_block)]
    rejected(lambda: integrate(836, source, wrong, body_plan), "duplicate body source block")
    wrong_plan = copy.deepcopy(body_plan)
    wrong_target = wrong_plan["by_name"][836][0]["batch"]["targets"][0]
    wrong_target.pop("target_id")
    rejected(lambda: integrate(836, source, [copy.deepcopy(source_block)], wrong_plan), "missing body target id")
    wrong_plan = copy.deepcopy(body_plan)
    wrong_target = wrong_plan["by_name"][836][0]["batch"]["targets"][0]
    wrong_target["source_end"] -= 1
    rejected(lambda: integrate(836, source, [copy.deepcopy(source_block)], wrong_plan), "wrong body source offset")
    wrong_plan = copy.deepcopy(body_plan)
    wrong_target = wrong_plan["by_name"][836][0]["batch"]["targets"][0]
    next(part for part in wrong_target["parts"] if part["kind"] == "prose")["display_text"] = "invented semantics"
    rejected(lambda: integrate(836, source, [copy.deepcopy(source_block)], wrong_plan), "semantic prose display change")
    wrong_plan = copy.deepcopy(body_plan)
    wrong_plan["by_name"][836][0]["batch"]["targets"].append(copy.deepcopy(
        wrong_plan["by_name"][836][0]["batch"]["targets"][0]
    ))
    rejected(lambda: integrate(836, source, [copy.deepcopy(source_block)], wrong_plan), "overlapping body targets")
    wrong = [copy.deepcopy(source_block)]
    crossing = copy.deepcopy(source_block["inline_sanskrit"][0])
    quote_end = sum(len(part["text"]) for part in target["parts"][:2])
    crossing["start"] = quote_end - 1
    crossing["end"] = quote_end + len(target["parts"][2]["text"]) + 1
    crossing["text"] = source_block["text"][crossing["start"]:crossing["end"]]
    wrong[0]["inline_sanskrit"].append(crossing)
    rejected(lambda: integrate(836, source, wrong, body_plan), "overlapping annotation partitions")
    print(json.dumps({"accepted_units": 5, "accepted_words": 31,
                      "body_group": "synthetic packet replay passed",
                      "intentional_corruptions_rejected": 16,
                      "source_and_receipt_replay": "pass",
                      "scope": "accepted units only, not full-reader completion"}))


if __name__ == "__main__":
    main()
