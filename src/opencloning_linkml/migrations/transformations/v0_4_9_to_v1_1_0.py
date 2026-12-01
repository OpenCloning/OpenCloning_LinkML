"""
Migrate data from version 0.4.9 to 1.1.0: AnnotationSource is removed from the model.

Version 1.0.0 only added classes to 0.4.9, so data from both versions is validated with the
1.0.0 model.

The annotation tools (pLannotate) write their results as features of the annotated sequence,
so the annotation step is not kept as a source. For each chain of annotations starting from a
sequence that is not the output of an AnnotationSource (the "root"):

- The AnnotationSource(s) and the sequences they output are removed.
- The root sequence is replaced by the last annotated sequence, keeping the root id, so that it
  becomes the output of the root source.
- Every reference to a removed sequence (source inputs, associated files) points to the root.
- If the root source has no ``output_name`` / ``database_id``, it takes those of the annotation.
"""

from ..model_archive.v1_0_0 import CloningStrategy as old_CloningStrategy
from ..model_archive.v1_1_0 import CloningStrategy as new_CloningStrategy


def migrate_0_4_9_to_1_1_0(data: dict) -> dict:
    old_dict = old_CloningStrategy.model_validate(data).model_dump()

    annotation_sources = {s["id"]: s for s in old_dict["sources"] if s["type"] == "AnnotationSource"}
    if not annotation_sources:
        return new_CloningStrategy.model_validate(old_dict).model_dump()

    def find_root(sequence_id: int) -> int:
        # The output of a source has the same id as the source
        while sequence_id in annotation_sources:
            sequence_id = annotation_sources[sequence_id]["input"][0]["sequence"]
        return sequence_id

    # Removed sequence id -> root sequence id
    id_map = {source_id: find_root(source_id) for source_id in annotation_sources}

    # The last annotation of each root is the one with the highest id (sources are created in order)
    last_annotation = {}
    for source_id, root_id in id_map.items():
        last_annotation[root_id] = max(source_id, last_annotation.get(root_id, source_id))

    sequences = {s["id"]: s for s in old_dict["sequences"]}
    sources = {s["id"]: s for s in old_dict["sources"]}
    for root_id, annotation_id in last_annotation.items():
        sequences[root_id] = {**sequences[annotation_id], "id": root_id}
        annotation_source = annotation_sources[annotation_id]
        for key in ["output_name", "database_id"]:
            if sources[root_id].get(key) is None and annotation_source.get(key) is not None:
                sources[root_id][key] = annotation_source[key]

    old_dict["sequences"] = [s for s in sequences.values() if s["id"] not in id_map]
    old_dict["sources"] = [s for s in sources.values() if s["id"] not in id_map]

    for source in old_dict["sources"]:
        for source_input in source["input"]:
            source_input["sequence"] = id_map.get(source_input["sequence"], source_input["sequence"])

    for file in old_dict.get("files") or []:
        file["sequence_id"] = id_map.get(file["sequence_id"], file["sequence_id"])

    return new_CloningStrategy.model_validate(old_dict).model_dump()
