#!/usr/bin/env python3
"""Focused, prejoined checks for frozen Chinmayananda Gītā quote bindings."""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUILDER_PATH = ROOT / "scripts/build_chinmayananda_commentary_quotes.py"
COMMENTARY_PATH = ROOT / "gita/vishnu-sahasranama/chinmayananda.json"
PREJOINED_PATH = ROOT / "gita/vishnu-sahasranama/commentary-quotes.json"

EXPECTED_TRANSLATIONS = {
    "name-104-paragraph-0-span-0": "I am among the Vasus the Paavakah",
    "name-107-paragraph-1-span-1": "I am the Seer in all the fields-of-experiences everywhere",
    "name-132-paragraph-1-span-0": "among the Poets, I am Usanas, Sukra — Aachaarya",
    "name-674-paragraph-0-span-0": "Among the nagas, the many-hooded serpents, I am Ananta.",
    "name-674-paragraph-0-span-1": "Among the serpents I am Vaasuki",
    "name-914-paragraph-1-span-0": "That which is night to all beings, in that the self-controlled man wakes; where all beings are awake, that is the night for the Sage (Muni) who sees.",
    "name-555-paragraph-1-span-0": "They (wise people) speak of the indestructible Pippal Tree (ficus Religiosa) having its root above and branches below.",
}


def load_builder():
    spec = importlib.util.spec_from_file_location("commentary_quote_builder", BUILDER_PATH)
    if not spec or not spec.loader:
        raise RuntimeError("could not load commentary quote builder")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    builder = load_builder()
    bindings = builder.load_quote_bindings()
    commentary = json.loads(COMMENTARY_PATH.read_text(encoding="utf-8"))
    prejoined = json.loads(PREJOINED_PATH.read_text(encoding="utf-8"))["quotes"]
    if len(prejoined) != builder.EXPECTED_QUOTE_COUNT:
        raise AssertionError("prejoined registry does not contain the closed quote population")

    rebound = builder.bind_quotes(copy.deepcopy(prejoined), bindings, commentary)
    expected_ids = {binding["id"] for binding in bindings}
    if len(rebound) != builder.EXPECTED_QUOTE_COUNT or {quote["id"] for quote in rebound} != expected_ids:
        raise AssertionError("frozen binding IDs do not close over all 142 quotes")
    translations = {quote["id"]: quote["chinmayananda_translation"] for quote in rebound}
    for quote_id, expected in EXPECTED_TRANSLATIONS.items():
        if translations.get(quote_id) != expected:
            raise AssertionError(f"{quote_id}: frozen author translation differs")

    shifted = copy.deepcopy(prejoined)
    name_107 = next(quote for quote in shifted if quote["name_number"] == 107)
    name_107["id"] = "name-107-paragraph-1-span-0"
    rebound_shifted = builder.bind_quotes(shifted, bindings, commentary)
    if next(quote for quote in rebound_shifted if quote["name_number"] == 107)["id"] != "name-107-paragraph-1-span-1":
        raise AssertionError("name 107 did not retain its frozen identity after a span offset change")

    ambiguous_payload = {
        "schema_version": 1,
        "kind": "chinmayananda-gita-quote-source-bindings",
        "baseline": {"quote_count": builder.EXPECTED_QUOTE_COUNT},
        "bindings": copy.deepcopy(bindings),
    }
    ambiguous_payload["bindings"][-1]["anchor"] = copy.deepcopy(ambiguous_payload["bindings"][0]["anchor"])
    try:
        builder.validate_quote_bindings(ambiguous_payload)
    except ValueError:
        pass
    else:
        raise AssertionError("ambiguous duplicate stable anchors were accepted")

    print(json.dumps({
        "bindings": len(bindings),
        "prejoined_quotes": len(prejoined),
        "author_translations": sum(value is not None for value in translations.values()),
        "known_translations": len(EXPECTED_TRANSLATIONS),
        "name_107_id": "name-107-paragraph-1-span-1",
        "ambiguous_duplicate_anchors": "rejected",
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
