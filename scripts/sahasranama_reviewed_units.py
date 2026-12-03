"""Compile hash-pinned, independently reviewed source partitions.

This consumes semantic decisions; it never invents a reading, translation,
derivation, citation, or a source boundary.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import unicodedata
from pathlib import Path

from validate_sahasranama_producer_packet import validate as validate_producer

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "internal/sanskrit_reviews/accepted-unit-integrations.json"
SLOT = re.compile(r"\{([\d,\s]+):([^}]*)\}")
PART_KINDS = {"unit", "prose", "format", "attribution", "alternate"}


def normalized_whitespace(text: str) -> str:
    return " ".join(text.split())


def target_container(target: dict) -> str:
    container = target.get("container", "footnote")
    if container not in {"footnote", "body"}:
        raise ValueError(f"unsupported integration container: {container!r}")
    return container


def target_identity(number: int, target: dict) -> tuple:
    container = target_container(target)
    if container == "footnote":
        footnote_id = target.get("footnote_id")
        if not footnote_id:
            raise ValueError("footnote integration target lacks footnote_id")
        return number, "footnote", footnote_id, target["source_paragraph_index"]
    target_id = target.get("target_id")
    if not isinstance(target_id, str) or not target_id:
        raise ValueError("body integration target lacks a stable target_id")
    return number, "body", target_id


def source_span(target: dict, commentary: str) -> tuple[str, int, int]:
    try:
        paragraph = normalized_whitespace(commentary.split("\n\n")[target["source_paragraph_index"]])
    except (IndexError, KeyError) as error:
        raise ValueError("integration source paragraph is unavailable") from error
    if target_container(target) != "body":
        if paragraph != target["source_text"]:
            raise ValueError("partition differs from reviewed source paragraph")
        return paragraph, 0, len(paragraph)
    start, end = target.get("source_start"), target.get("source_end")
    if not isinstance(start, int) or not isinstance(end, int) or start < 0 or end < start or end > len(paragraph):
        raise ValueError("body integration source offsets are invalid")
    if paragraph[start:end] != target["source_text"]:
        raise ValueError("body integration source span does not replay the full original paragraph")
    return paragraph, start, end


def content_sequence(text: str) -> tuple[str, ...]:
    # Preserve word boundaries as well as letters: "a part" is not "apart".
    tokens, current = [], []
    for char in text:
        if unicodedata.category(char)[0] in {"L", "N", "M"}:
            current.append(char)
        elif current:
            tokens.append("".join(current))
            current = []
    if current:
        tokens.append("".join(current))
    return tuple(tokens)


def display_text(part: dict) -> str:
    value = part["text"]
    if "display_text" not in part:
        return value
    if part["kind"] != "prose":
        raise ValueError("display_text is only allowed for prose partitions")
    displayed = part["display_text"]
    if not isinstance(displayed, str) or content_sequence(displayed) != content_sequence(value):
        raise ValueError("prose display_text changes letters or numbers")
    if any(
        not (char.isspace() or unicodedata.category(char).startswith("P"))
        for char in displayed if unicodedata.category(char)[0] not in {"L", "N", "M"}
    ):
        raise ValueError("prose display_text contains non-punctuation formatting")
    return displayed


def pinned_json(record: dict) -> tuple[Path, dict]:
    path = (ROOT / record["path"]).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError("review inputs must be repository-local")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != record["sha256"]:
        raise ValueError(f"review input hash changed: {record['path']}")
    return path, json.loads(raw)


def load_plan(path: Path = MANIFEST) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError("unsupported accepted-unit integration schema")
    plans, seen_units, seen_targets = {}, set(), set()
    for batch in data["batches"]:
        producer_path, producer = pinned_json(batch["producer"])
        packet_path, packet = pinned_json(batch["packet"])
        _, review = pinned_json(batch["review"])
        errors = validate_producer(producer_path, packet_path)
        if errors:
            raise ValueError("\n".join(errors))
        number = batch["name_number"]
        if number != producer["name_number"] or number != packet["name_number"]:
            raise ValueError("integration name differs from reviewed inputs")
        key = f"{number:04d}"
        hashes = review["input_hashes"]
        if (hashes.get(f"producer_name_{key}") != batch["producer"]["sha256"]
                or hashes.get(f"reader_packet_name_{key}") != batch["packet"]["sha256"]):
            raise ValueError(f"name {number}: independent review is stale")
        for evidence in batch.get("evidence_inputs", []):
            witness = (ROOT / evidence["path"]).resolve()
            if not witness.is_relative_to(ROOT) or hashlib.sha256(witness.read_bytes()).hexdigest() != evidence["sha256"]:
                raise ValueError(f"reviewed evidence changed: {evidence['path']}")
            if hashes.get(evidence["review_key"]) != evidence["sha256"]:
                raise ValueError(f"evidence hash was not independently reviewed: {evidence['path']}")
        reports = {row["id"]: row for row in review["unit_reports"]}
        units = {unit["id"]: unit for unit in producer["units"]}
        expected_ids = batch["unit_ids"]
        if len(expected_ids) != len(set(expected_ids)) or set(expected_ids) - units.keys():
            raise ValueError(f"name {number}: integration unit population differs")
        for unit_id in expected_ids:
            if unit_id in seen_units:
                raise ValueError(f"duplicate reviewed unit: {unit_id}")
            seen_units.add(unit_id)
            unit, report = units[unit_id], reports.get(unit_id, {})
            indices = list(range(len(unit["words"])))
            checked = report.get("words_reviewed", {})
            if (unit["status"] != "producer-reviewed" or unit["unresolved"]
                    or report.get("status") != "accepted"
                    or checked.get("reviewed_indices") != indices
                    or checked.get("expected_indices") != indices):
                raise ValueError(f"unit is not independently accepted in full: {unit_id}")
        bound_ids = []
        for target in batch["targets"]:
            target_id = target_identity(number, target)
            if target_id in seen_targets:
                raise ValueError(f"duplicate integration target: {target_id}")
            seen_targets.add(target_id)
            parts = target["parts"]
            if not parts or "".join(p["text"] for p in parts) != target["source_text"]:
                raise ValueError(f"source partition does not replay: {target_id}")
            source_span(target, packet["source_name"]["commentary"])
            for part in parts:
                if part["kind"] not in PART_KINDS or not part["text"]:
                    raise ValueError(f"invalid source partition segment: {target_id}")
                display_text(part)
                if part["kind"] == "format" and any(c.isalnum() for c in part["text"]):
                    raise ValueError("format-only partition contains substantive text")
                if part["kind"] in {"unit", "alternate", "attribution"}:
                    if part.get("unit_id") not in expected_ids:
                        raise ValueError("source partition refers to an unaccepted unit")
                if part["kind"] == "unit":
                    unit_id = part["unit_id"]
                    if part["text"] != units[unit_id]["source_text"]:
                        raise ValueError(f"unit changes its printed source: {unit_id}")
                    if part.get("presentation_kind") not in {"formula", "quotation"}:
                        raise ValueError(f"missing semantic presentation kind: {unit_id}")
                    if part["presentation_kind"] == "quotation" and not part.get("citation", {}).get("label"):
                        raise ValueError(f"quotation lacks its declared source label: {unit_id}")
                    bound_ids.append(unit_id)
        if bound_ids != expected_ids:
            raise ValueError(f"name {number}: ordered source partition unit coverage differs")
        plans.setdefault(number, []).append({
            "batch": batch, "units": units,
            "source_commentary": packet["source_name"]["commentary"],
        })
    return {"by_name": plans, "unit_ids": seen_units, "target_ids": seen_targets}


def reader_word(word: dict) -> dict:
    result = copy.deepcopy(word)
    root = result.get("root")
    if isinstance(root, dict):
        result["root_details"] = root
        result["root"] = root["form"]
        result["rootGloss"] = root["gloss"]
        source = root["dhatupatha"]
        note = f"{root['gana']}; {root['pada']}. Dhātupāṭha {source['locus']}."
        result["note"] = " ".join(p for p in (result.get("note"), note) if p)
    return result


def segment_glosses(segments: list[dict], english: str, slots: str) -> list[dict]:
    """Use exact contiguous portions of the accepted English, never gloss joins."""
    mapped, position, previous = [], 0, 0
    for match in SLOT.finditer(slots):
        position += match.start() - previous
        mapped.append((position, position + len(match[2]), {int(i) for i in match[1].split(",")}))
        position += len(match[2])
        previous = match.end()
    result = copy.deepcopy(segments)
    for segment in result:
        ids = set(segment.get("word_indices", []))
        if len(ids) < 2 or segment.get("group_gloss"):
            continue
        selected = [row for row in mapped if row[2] & ids]
        if not selected or set.union(*(row[2] for row in selected)) != ids:
            continue
        start, end = selected[0][0], selected[-1][1]
        if any(a < end and b > start and not indices <= ids for a, b, indices in mapped):
            continue
        segment["group_gloss"] = english[start:end]
    return result


def compile_unit(unit: dict, part: dict, batch: dict, paragraph_index: int) -> dict:
    kind = part["presentation_kind"]
    citation = copy.deepcopy(part.get("citation"))
    block = {
        "type": "sanskrit-unit", "id": unit["id"], "kind": kind,
        "source_paragraph_index": paragraph_index,
        "printed_text": unit["source_text"],
        "devanagari": unit["devanagari"], "iast": unit["iast"],
        "words": [reader_word(word) for word in unit["words"]],
        "source_segments": segment_glosses(unit["source_segments"], unit["english"], unit["english_slots"]),
        "english": unit["english"], "english_slots": unit["english_slots"],
        "english_source": "site-literal-translation",
        "citation": citation,
        "display_citation": citation["label"] if citation else "",
        "evidence_role": "claim_evidence" if kind == "quotation" else "derivation_formula",
        "review_receipt": {
            "producer": batch["producer"], "review": batch["review"],
            "packet": batch["packet"], "unit_id": unit["id"],
        },
    }
    if part.get("editorial_note"):
        block["editorial_note"] = part["editorial_note"]
    return block


def partition_source(block: dict, target: dict, units: dict, batch: dict) -> tuple[list[dict], dict]:
    if block.get("type") != "prose" or block.get("text") != target["source_text"]:
        raise ValueError("reviewed source target changed before integration")
    container = target_container(target)
    if container == "footnote" and not block.get("display_devanagari"):
        raise ValueError("expected former display-fragment source target")
    ranges, position = [], 0
    for index, part in enumerate(target["parts"]):
        end = position + len(part["text"])
        ranges.append((position, end, index, part))
        position = end
    occurrences = []
    for annotation in block.get("inline_sanskrit", []):
        if block["text"][annotation.get("start", -1):annotation.get("end", -1)] != annotation.get("text"):
            raise ValueError(f"legacy occurrence does not replay source text: {annotation.get('id')}")
        overlaps = [(start, end, index, part) for start, end, index, part in ranges
                    if start < annotation["end"] and end > annotation["start"] and part["kind"] != "format"]
        if len(overlaps) != 1:
            raise ValueError(f"legacy occurrence crosses semantic source partitions: {annotation['id']}")
        start, end, index, part = overlaps[0]
        if not (start <= annotation["start"] < annotation["end"] <= end):
            raise ValueError(f"legacy occurrence is not fully source-contained: {annotation['id']}")
        occurrences.append({
            "id": annotation["id"], "text": annotation["text"],
            "start": annotation["start"], "end": annotation["end"],
            "part_index": index, "disposition": part["kind"],
            "unit_id": part.get("unit_id"),
        })
    children = []
    for start, end, _, part in ranges:
        if part["kind"] == "unit":
            children.append(compile_unit(units[part["unit_id"]], part, batch, target["source_paragraph_index"]))
        elif part["kind"] == "prose":
            shown = display_text(part)
            annotations = []
            for annotation in block.get("inline_sanskrit", []):
                if start <= annotation["start"] and annotation["end"] <= end:
                    local_end = annotation["end"] - start
                    if shown[:local_end] != part["text"][:local_end]:
                        raise ValueError(
                            f"display_text affects reviewed annotation: {annotation['id']}"
                        )
                    annotation = copy.deepcopy(annotation)
                    annotation["start"] -= start
                    annotation["end"] -= start
                    annotations.append(annotation)
            if container == "body":
                prose = copy.deepcopy(block)
                prose["text"] = shown
                prose["inline_sanskrit"] = annotations
                children.append(prose)
            else:
                children.append({
                    "type": "prose", "text": part["text"], "source_paragraph_index": target["source_paragraph_index"],
                    "inline_sanskrit": annotations, "content_class": "printed_footnote_prose",
                    "render_mode": "footnote_note", "source_authority": "chinmayananda_prose",
                    "citation_completeness": "term_only", "promotion_eligible": False,
                    "literal_translation_source": "none", "evidence_role": "note_prose",
                    "evidence_shape": "none", "interaction_mode": "prose_note", "translation_surface": "none",
                })
    coverage = {
        "source_paragraph_index": target["source_paragraph_index"],
        "source_text": target["source_text"], "parts": copy.deepcopy(target["parts"]),
        "legacy_occurrences": occurrences,
    }
    if container == "body":
        coverage.update({
            "container": "body", "target_id": target["target_id"],
            "source_start": target["source_start"], "source_end": target["source_end"],
        })
    return children, coverage


def integrate(number: int, commentary: str, blocks: list[dict], plan: dict) -> None:
    def notes(items):
        for block in items:
            if block.get("type") == "footnote":
                yield block
                yield from notes(block.get("blocks", []))

    for prepared in plan["by_name"].get(number, []):
        if commentary != prepared["source_commentary"]:
            raise ValueError(f"name {number}: source changed since the linguistic review")
        batch = prepared["batch"]
        for target in batch["targets"]:
            target_identity(number, target)
            source_span(target, commentary)
            container = target_container(target)
            if container == "footnote":
                parents = [b for b in notes(blocks) if b["id"] == target["footnote_id"]]
                if len(parents) != 1:
                    raise ValueError(f"reviewed footnote target is not unique: {target['footnote_id']}")
                parent = parents[0]
                matches = [(i, b) for i, b in enumerate(parent["blocks"])
                           if b.get("source_paragraph_index") == target["source_paragraph_index"]
                           and b.get("text") == target["source_text"]]
                if len(matches) != 1:
                    raise ValueError(f"reviewed source block is not unique: {target['footnote_id']}")
                index, original = matches[0]
                children, coverage = partition_source(original, target, prepared["units"], batch)
                parent["blocks"][index:index + 1] = children
                parent.setdefault("reviewed_partitions", []).append(coverage)
                if len({b.get("evidence_role") for b in parent["blocks"]}) > 1:
                    parent["bundle_contract"] = "typed_children"
                continue

            matches = [(i, b) for i, b in enumerate(blocks)
                       if b.get("type") == "prose"
                       and b.get("source_paragraph_index") == target["source_paragraph_index"]
                       and b.get("text") == target["source_text"]]
            if len(matches) != 1:
                raise ValueError(f"reviewed body source block is not unique: {target['target_id']}")
            index, original = matches[0]
            children, coverage = partition_source(original, target, prepared["units"], batch)
            blocks[index:index + 1] = [{
                "type": "reviewed-passage-group", "id": target["target_id"],
                "source_paragraph_index": target["source_paragraph_index"],
                "source_start": target["source_start"], "source_end": target["source_end"],
                "source_text": target["source_text"], "blocks": children,
                "reviewed_partitions": [coverage],
            }]


def validate_integrations(names: list[dict], plan: dict) -> dict:
    observed, target_ids, ascii_candidates = {}, set(), []
    targets = {target_identity(number, t): t
               for number, batches in plan["by_name"].items()
               for prepared in batches for t in prepared["batch"]["targets"]}

    def walk(blocks):
        for block in blocks:
            yield block
            yield from walk(block.get("blocks", []))

    for name in names:
        number = name["number"]
        source = name.get("chinmayananda", {})
        for block in walk(source.get("blocks", [])):
            if block.get("type") == "sanskrit-unit":
                if block["id"] in observed:
                    raise ValueError(f"duplicate compiled reviewed unit: {block['id']}")
                observed[block["id"]] = block
            for coverage in block.get("reviewed_partitions", []):
                if block.get("type") == "reviewed-passage-group":
                    identity = (number, "body", block.get("id"))
                else:
                    identity = (number, "footnote", block.get("id"), coverage["source_paragraph_index"])
                if identity in target_ids:
                    raise ValueError("duplicate reviewed source partition")
                target_ids.add(identity)
                target = targets.get(identity)
                if not target or coverage["parts"] != target["parts"] or coverage["source_text"] != target["source_text"]:
                    raise ValueError("compiled source partition differs from its accepted boundaries")
                container = target_container(target)
                if container == "body":
                    if (
                        coverage.get("container") != "body"
                        or coverage.get("target_id") != target["target_id"]
                        or coverage.get("source_start") != target["source_start"]
                        or coverage.get("source_end") != target["source_end"]
                        or block.get("source_start") != target["source_start"]
                        or block.get("source_end") != target["source_end"]
                    ):
                        raise ValueError("compiled body partition lost its source identity")
                expected_order = [(p["kind"], p.get("unit_id") if p["kind"] == "unit" else display_text(p))
                                  for p in target["parts"] if p["kind"] in {"unit", "prose"}]
                actual_children = [b for b in block["blocks"]
                                   if b.get("source_paragraph_index") == coverage["source_paragraph_index"]]
                actual_order = [("unit", b["id"]) if b.get("type") == "sanskrit-unit" else ("prose", b.get("text"))
                                for b in actual_children]
                if actual_order != expected_order:
                    raise ValueError("reviewed source units or prose are out of source order")
                if "".join(p["text"] for p in coverage["parts"]) != coverage["source_text"]:
                    raise ValueError("compiled source partition loses text")
                source_paragraph, start, end = source_span(target, source["commentary"])
                if container == "body" and source_paragraph[start:end] != coverage["source_text"]:
                    raise ValueError("compiled body partition differs from commentary source span")
                child_index, source_position = 0, 0
                for part_index, part in enumerate(coverage["parts"]):
                    part_end = source_position + len(part["text"])
                    if part["kind"] in {"unit", "prose"}:
                        child = actual_children[child_index]
                        child_index += 1
                        if part["kind"] == "prose":
                            expected_annotations = [
                                {
                                    "id": occurrence["id"], "text": occurrence["text"],
                                    "start": occurrence["start"] - source_position,
                                    "end": occurrence["end"] - source_position,
                                }
                                for occurrence in coverage["legacy_occurrences"]
                                if occurrence["part_index"] == part_index
                                and occurrence["disposition"] == "prose"
                            ]
                            actual_annotations = [
                                {key: annotation[key] for key in ("id", "text", "start", "end")}
                                for annotation in child.get("inline_sanskrit", [])
                            ]
                            if actual_annotations != expected_annotations:
                                raise ValueError("compiled prose annotations are not explicitly rebased")
                    source_position = part_end
                for occurrence in coverage["legacy_occurrences"]:
                    if coverage["source_text"][occurrence["start"]:occurrence["end"]] != occurrence["text"]:
                        raise ValueError("compiled legacy occurrence no longer replays source")
                    if occurrence["disposition"] != "prose":
                        ascii_candidates.append(occurrence["id"])
    if set(observed) != plan["unit_ids"] or target_ids != plan["target_ids"]:
        raise ValueError("compiled reviewed-unit or source-target population differs")
    if len(ascii_candidates) != len(set(ascii_candidates)):
        raise ValueError("duplicate occurrence in reviewed source partitions")
    for prepared_list in plan["by_name"].values():
        for prepared in prepared_list:
            batch = prepared["batch"]
            for target in batch["targets"]:
                for part in target["parts"]:
                    if part["kind"] != "unit":
                        continue
                    expected = compile_unit(prepared["units"][part["unit_id"]], part, batch, target["source_paragraph_index"])
                    if observed[part["unit_id"]] != expected:
                        raise ValueError(f"compiled unit differs from accepted record: {part['unit_id']}")
    return {"unit_count": len(observed), "replacement_count": len(target_ids),
            "display_replacement_count": sum(target_container(t) == "footnote" for t in targets.values()),
            "source_occurrence_ids": ascii_candidates,
            "word_count": sum(len(block["words"]) for block in observed.values())}
