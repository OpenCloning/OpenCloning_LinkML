"""
Migrate data from version 0.4.9 to 1.1.0: AnnotationSource is removed from the model.

Version 1.0.0 only added classes to 0.4.9, so data from both versions is validated with the
1.0.0 model.

The annotation tools (pLannotate) write their results as features of the annotated sequence, so
each AnnotationSource is spliced out of the tree: its input sequence takes the annotated content,
and whatever used the annotated sequence now uses the input sequence.

The only information of the annotation report that pLannotate does not write in the GenBank file
is the id of the hit. For swissprot and Rfam hits, it is added to the feature as a db_xref.
"""

import re

from ..model_archive.v1_0_0 import CloningStrategy as old_CloningStrategy
from ..model_archive.v1_1_0 import CloningStrategy as new_CloningStrategy

QUALIFIER_INDENT = " " * 21


def report_db_xref(report: dict) -> str | None:
    """The db_xref of a pLannotate hit, for the databases that have public accessions."""
    if report["database"] == "swissprot" and report["sseqid"]:
        return f"UniProtKB/Swiss-Prot:{report['sseqid']}"
    if report["database"] == "Rfam":
        # pLannotate keeps the Rfam accession only in the description: "Accession: RF00106 - RNAI"
        match = re.search(r"\bRF\d{5}\b", report["Description"] or "")
        if match:
            return f"RFAM:{match.group()}"
    return None


def parse_features(lines: list[str]) -> list[dict]:
    """Features of a GenBank file: location, qualifiers and index of their last line."""
    start = next(i for i, line in enumerate(lines) if line.startswith("FEATURES"))
    end = next(i for i, line in enumerate(lines) if i > start and not line.startswith(" "))
    features = []
    for i in range(start + 1, end):
        line = lines[i]
        if not line.startswith(QUALIFIER_INDENT):
            features.append({"location": line[21:].strip(), "qualifiers": {}, "last_line": i})
            qualifier = None
            continue
        content = line[21:].strip()
        if content.startswith("/"):
            qualifier, _, value = content[1:].partition("=")
            features[-1]["qualifiers"].setdefault(qualifier, []).append(value)
        elif qualifier is None:
            features[-1]["location"] += content
        else:
            features[-1]["qualifiers"][qualifier][-1] += content
        features[-1]["last_line"] = i
    return features


def add_db_xrefs(genbank: str, reports: list[dict]) -> str:
    """Add a db_xref to the feature of each pLannotate hit that has one."""
    lines = genbank.split("\n")
    length_match = re.search(r"(\d+) bp", lines[0])
    if not lines[0].startswith("LOCUS") or not length_match or not any(line.startswith("FEATURES") for line in lines):
        return genbank
    length = int(length_match.group(1))
    features = parse_features(lines)

    insertions = []
    for report in reports:
        db_xref = report_db_xref(report)
        if db_xref is None:
            continue
        # start_location is 0-based, end_location is 1-based. If start > end, the feature spans the origin.
        start, end = report["start_location"], report["end_location"]
        ranges = {(start + 1, end)} if start < end else {(start + 1, length), (1, end)}
        strand_is_complement = report["strand"] == -1
        labels = {report["Feature"], f"{report['Feature']} (fragment)"}
        for feature in features:
            qualifiers = feature["qualifiers"]
            if (
                {(int(a), int(b)) for a, b in re.findall(r"(\d+)\.\.(\d+)", feature["location"])} == ranges
                and ("complement" in feature["location"]) == strand_is_complement
                and qualifiers.get("database") == [f'"{report["database"]}"']
                and any(label.strip('"') in labels for label in qualifiers.get("label", []))
                and f'"{db_xref}"' not in qualifiers.get("db_xref", [])
            ):
                insertions.append((feature["last_line"] + 1, f'{QUALIFIER_INDENT}/db_xref="{db_xref}"'))
                break

    for index, line in sorted(insertions, reverse=True):
        lines.insert(index, line)
    return "\n".join(lines)


def migrate_0_4_9_to_1_1_0(data: dict) -> dict:
    data = old_CloningStrategy.model_validate(data).model_dump()
    sources = {s["id"]: s for s in data["sources"]}
    sequences = {s["id"]: s for s in data["sequences"]}

    for annotation in [s for s in data["sources"] if s["type"] == "AnnotationSource"]:
        # The output of a source has the same id as the source
        annotated_id = annotation["id"]
        parent_id = annotation["input"][0]["sequence"]

        annotated_sequence = sequences.pop(annotated_id)
        if annotated_sequence.get("file_content") and annotation["annotation_report"]:
            annotated_sequence["file_content"] = add_db_xrefs(
                annotated_sequence["file_content"], annotation["annotation_report"]
            )

        del sources[annotated_id]
        sequences[parent_id] = {**annotated_sequence, "id": parent_id}
        for key in ["output_name", "database_id"]:
            if sources[parent_id][key] is None:
                sources[parent_id][key] = annotation[key]

        for source in sources.values():
            for source_input in source["input"]:
                if source_input["sequence"] == annotated_id:
                    source_input["sequence"] = parent_id
        for file in data["files"] or []:
            if file["sequence_id"] == annotated_id:
                file["sequence_id"] = parent_id

    data["sources"] = list(sources.values())
    data["sequences"] = list(sequences.values())
    return new_CloningStrategy.model_validate(data).model_dump()
