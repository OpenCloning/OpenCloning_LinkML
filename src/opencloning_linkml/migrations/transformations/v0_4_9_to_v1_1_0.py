"""
Migrate data from version 0.4.9 to 1.1.0: AnnotationSource is removed from the model.

Version 1.0.0 only added classes to 0.4.9, so data from both versions is validated with the
1.0.0 model.

The annotation tools (pLannotate) write their results as features of the annotated sequence, so
each AnnotationSource is spliced out of the tree: its input sequence takes the annotated content,
and whatever used the annotated sequence now uses the input sequence.
"""

from ..model_archive.v1_0_0 import CloningStrategy as old_CloningStrategy
from ..model_archive.v1_1_0 import CloningStrategy as new_CloningStrategy


def migrate_0_4_9_to_1_1_0(data: dict) -> dict:
    data = old_CloningStrategy.model_validate(data).model_dump()
    sources = {s["id"]: s for s in data["sources"]}
    sequences = {s["id"]: s for s in data["sequences"]}

    for annotation in [s for s in data["sources"] if s["type"] == "AnnotationSource"]:
        # The output of a source has the same id as the source
        annotated_id = annotation["id"]
        parent_id = annotation["input"][0]["sequence"]

        del sources[annotated_id]
        sequences[parent_id] = {**sequences.pop(annotated_id), "id": parent_id}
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
