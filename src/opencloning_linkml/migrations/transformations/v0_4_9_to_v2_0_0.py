"""
Migrate data from version 0.4.9 to 2.0.0: AnnotationSource is removed from the model.

Version 1.0.0 only added classes to 0.4.9, so data from both versions is validated with the
1.0.0 model.

The annotation tools (pLannotate) write their results as features of the annotated sequence, so
each AnnotationSource is spliced out of the tree: its input sequence takes the annotated content,
and whatever used the annotated sequence now uses the input sequence.

The source of the input sequence takes the `output_name` and `database_id` of the AnnotationSource, and keeps its
own only when the annotation has none. Both can have a database id (in OpenCloning with eLabFTW, when the input
sequence and the annotated sequence were saved as separate entries): then the id of the input is dropped on purpose,
since a source can only hold one id and the kept content is the annotated sequence's.

The only information of the annotation report that pLannotate does not write in the GenBank file
is the id of the hit. For swissprot and Rfam hits, it is added to the feature as a db_xref. This
needs Biopython (the `migration` extra), which is only imported when there is a db_xref to add.

Files associated with the annotated sequence are moved to its input sequence. If a file with the
same name is already associated with it, the moved file gets a suffix (a.ab1 -> a_2.ab1), so that
both files are kept.
"""

import os
import re
import warnings
from io import StringIO
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from Bio.SeqFeature import SeqFeature

from ..model_archive.v1_0_0 import CloningStrategy as old_CloningStrategy
from ..model_archive.v2_0_0 import CloningStrategy as new_CloningStrategy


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


def is_report_feature(feature: "SeqFeature", report: dict, sequence_length: int) -> bool:
    """Whether the feature is the one pLannotate created for this hit (same location, database and label)."""
    # start_location is 0-based, end_location is 1-based. If start > end, the feature spans the origin.
    start, end = report["start_location"], report["end_location"]
    ranges = {(start, end)} if start < end else {(start, sequence_length), (0, end)}
    labels = {report["Feature"], f"{report['Feature']} (fragment)"}
    return (
        {(int(part.start), int(part.end)) for part in feature.location.parts} == ranges
        and feature.location.strand == report["strand"]
        and feature.qualifiers.get("database") == [report["database"]]
        and any(label in labels for label in feature.qualifiers.get("label", []))
    )


def add_db_xrefs(genbank: str, reports: list[dict]) -> str:
    """Add a db_xref to the feature of each pLannotate hit that has one. Returns the input if nothing is added."""
    db_xrefs = [(report, db_xref) for report in reports if (db_xref := report_db_xref(report))]
    if not db_xrefs:
        return genbank

    try:
        from Bio import BiopythonWarning, SeqIO
    except ImportError as e:
        raise ImportError(
            "Migrating annotations made with pLannotate requires Biopython, "
            "install it with: pip install 'opencloning-linkml[migration]'"
        ) from e

    try:
        record = SeqIO.read(StringIO(genbank), "genbank")
    except ValueError:
        return genbank

    added = False
    for report, db_xref in db_xrefs:
        feature = next((f for f in record.features if is_report_feature(f, report, len(record))), None)
        if feature is not None and db_xref not in feature.qualifiers.get("db_xref", []):
            feature.qualifiers.setdefault("db_xref", []).append(db_xref)
            added = True

    if not added:
        return genbank
    output = StringIO()
    with warnings.catch_warnings():
        # Names longer than the 16 characters of the LOCUS field are common (OpenCloning writes them too)
        warnings.filterwarnings("ignore", message="Increasing length of locus line", category=BiopythonWarning)
        SeqIO.write(record, output, "genbank")
    return output.getvalue()


def unique_file_name(file: dict, files: list[dict]) -> str:
    """The name of the file, with a suffix if another file of the same sequence has the same name (a.ab1 -> a_2.ab1)."""
    taken = {f["file_name"] for f in files if f is not file and f["sequence_id"] == file["sequence_id"]}
    stem, extension = os.path.splitext(file["file_name"])
    name, i = file["file_name"], 1
    while name in taken:
        i += 1
        name = f"{stem}_{i}{extension}"
    return name


def migrate_0_4_9_to_2_0_0(data: dict) -> dict:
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
        # The kept content is the annotated one, so the annotation's name and database id are the ones that match it
        for key in ["output_name", "database_id"]:
            if annotation[key] is not None:
                sources[parent_id][key] = annotation[key]

        for source in sources.values():
            for source_input in source["input"]:
                if source_input["sequence"] == annotated_id:
                    source_input["sequence"] = parent_id
        # Files are moved, never removed or reordered: the OpenCloning frontend matches the files of a zip
        # to the files of the migrated cloning strategy by their position
        files = data["files"] or []
        for file in files:
            if file["sequence_id"] == annotated_id:
                file["sequence_id"] = parent_id
                file["file_name"] = unique_file_name(file, files)

    data["sources"] = list(sources.values())
    data["sequences"] = list(sequences.values())
    return new_CloningStrategy.model_validate(data).model_dump()
