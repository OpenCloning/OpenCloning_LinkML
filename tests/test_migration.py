import unittest
from opencloning_linkml.migrations import migrate
from opencloning_linkml.migrations.migrate import main as migrate_script_main
import glob
import os
import json
import tempfile
import shutil
from unittest.mock import patch

test_folder = os.path.dirname(__file__)


def added_db_xrefs(original: str, migrated: str) -> dict[str, list[str]]:
    """The db_xrefs added by the migration, as {"type location": db_xrefs}. Fails if anything else changed."""
    from io import StringIO

    from Bio import SeqIO

    original_record = SeqIO.read(StringIO(original), "genbank")
    migrated_record = SeqIO.read(StringIO(migrated), "genbank")
    assert migrated_record.seq == original_record.seq
    assert migrated_record.name == original_record.name
    assert len(migrated_record.features) == len(original_record.features)
    added = {}
    for original_feature, migrated_feature in zip(original_record.features, migrated_record.features):
        assert migrated_feature.type == original_feature.type
        assert migrated_feature.location == original_feature.location
        original_db_xrefs = original_feature.qualifiers.get("db_xref", [])
        new_db_xrefs = [x for x in migrated_feature.qualifiers.get("db_xref", []) if x not in original_db_xrefs]
        assert {**migrated_feature.qualifiers, "db_xref": original_db_xrefs} == {
            **original_feature.qualifiers,
            "db_xref": original_db_xrefs,
        }
        if new_db_xrefs:
            added[f"{migrated_feature.type} {migrated_feature.location}"] = new_db_xrefs
    return added


class TestMigration(unittest.TestCase):
    def test_0_2_6_1_to_0_2_8(self):
        from opencloning_linkml.migrations.model_archive.v0_2_6_1 import CloningStrategy as old_CloningStrategy
        from opencloning_linkml.migrations.model_archive.v0_2_8 import CloningStrategy as new_CloningStrategy

        for file in glob.glob(os.path.join(test_folder, "migration/v0.2.6.1/*.json")):
            with open(file, "r") as f:
                data = json.load(f)
            old_cloning_strategy = old_CloningStrategy(**data)
            migrated_data = migrate(data, "0.2.8")
            new_cloning_strategy = new_CloningStrategy(**migrated_data)

            old_dict = old_cloning_strategy.model_dump()
            new_dict = new_cloning_strategy.model_dump()

            # The only thing that changes is the addition of these fields
            old_dict["schema_version"] = "0.2.8"
            old_dict["backend_version"] = None
            old_dict["frontend_version"] = None

            self.assertEqual(old_dict, new_dict)

    def test_0_2_8_to_0_2_9(self):
        from opencloning_linkml.migrations.model_archive.v0_2_8 import (
            CloningStrategy as old_CloningStrategy,
            GibsonAssemblySource,
            UploadedFileSource,
        )
        from opencloning_linkml.migrations.model_archive.v0_2_9 import CloningStrategy as new_CloningStrategy

        # Test example files
        for file in glob.glob(os.path.join(test_folder, "migration/v0.2.6.1/*.json")):
            with open(file, "r") as f:
                data = json.load(f)

            old_CloningStrategy(**data)
            migrated_data = migrate(data, "0.2.9")
            # Sufficient that it can parse the data
            new_CloningStrategy(**migrated_data)

            # If we try again, we get none
            self.assertIsNone(migrate(migrated_data, "0.2.9"))

        # Test particular example
        # Test that the coordinates are converted correctly
        s1 = GibsonAssemblySource.model_validate(
            {
                "id": 1,
                "input": [2],
                "output": 3,
                "circular": False,
                "assembly": [
                    {
                        "left_location": {"start": 0, "end": 100, "strand": None},
                        # Inter-base location
                        "right_location": {"start": 0, "end": 0, "strand": None},
                        "sequence": 3,
                        "reverse_complemented": False,
                    }
                ],
            }
        )
        s2 = UploadedFileSource.model_validate(
            {
                "id": 2,
                "input": [],
                "output": 3,
                "coordinates": {"start": 0, "end": 100, "strand": None},
                "sequence_file_format": "fasta",
                "file_name": "test.fasta",
                "index_in_file": 0,
                "circularize": False,
            }
        )

        data = {
            "sources": [s1.model_dump(), s2.model_dump()],
            "sequences": [],
            "primers": [],
        }

        migrated_data = migrate(data, "0.2.9")
        cs = new_CloningStrategy(**migrated_data)
        self.assertEqual(cs.sources[0].assembly[0].left_location, "1..100")
        self.assertEqual(cs.sources[0].assembly[0].right_location, "0^1")
        self.assertEqual(cs.sources[1].coordinates, "1..100")

    def test_0_2_9_to_0_4_0(self):
        from opencloning_linkml.migrations.model_archive.v0_2_9 import CloningStrategy as old_CloningStrategy
        from opencloning_linkml.migrations.model_archive.v0_4_0 import CloningStrategy as new_CloningStrategy

        for file in glob.glob(os.path.join(test_folder, "migration/v0.2.9/*.json")):
            with open(file, "r") as f:
                data = json.load(f)

            old_CloningStrategy(**data)
            migrated_data = migrate(data, "0.4.0")
            new_cloning_strategy = new_CloningStrategy(**migrated_data)

            source_ids = [source.id for source in new_cloning_strategy.sources]
            sequence_ids = [sequence.id for sequence in new_cloning_strategy.sequences]
            self.assertEqual(source_ids, sequence_ids)
            self.assertEqual(source_ids, list(range(1, len(source_ids) + 1)))

            # Check that the file ids have been remapped
            if "files" in file:
                for file in migrated_data["files"]:
                    self.assertEqual(file["sequence_id"], 1)

    def test_0_4_0_to_0_4_6(self):
        from opencloning_linkml.migrations.model_archive.v0_4_6 import CloningStrategy as new_CloningStrategy

        with open(os.path.join(test_folder, "migration/v0.4.0/output_field.json"), "r") as f:
            data = json.load(f)
        self.assertIn("output", data["sources"][0])
        migrated_data = migrate(data, "0.4.6")
        # Just has to pass the validation
        new_CloningStrategy(**migrated_data)
        self.assertNotIn("output", migrated_data["sources"][0])

    def test_0_4_6_to_0_4_9_ManuallyTypedSource(self):
        from opencloning_linkml.migrations.model_archive.v0_4_9 import CloningStrategy as new_CloningStrategy

        with open(os.path.join(test_folder, "migration/v0.4.9/manually_typed.json"), "r") as f:
            data = json.load(f)
        self.assertIn("overhang_crick_3prime", data["sources"][0])
        self.assertIn("overhang_watson_3prime", data["sources"][0])
        self.assertIn("user_input", data["sources"][0])
        self.assertIn("circular", data["sources"][0])
        migrated_data = migrate(data, "0.4.9")

        # Passes the validation
        new_CloningStrategy(**migrated_data)
        self.assertNotIn("overhang_crick_3prime", migrated_data["sources"][0])
        self.assertNotIn("overhang_watson_3prime", migrated_data["sources"][0])
        self.assertNotIn("user_input", migrated_data["sources"][0])
        self.assertNotIn("circular", migrated_data["sources"][0])

    def test_0_4_6_to_0_4_9_RepositoryIdSource(self):
        from opencloning_linkml.migrations.model_archive.v0_4_9 import CloningStrategy as new_CloningStrategy

        with open(os.path.join(test_folder, "migration/v0.4.9/genbank_id.json"), "r") as f:
            data = json.load(f)
        self.assertIn("repository_id", data["sources"][0])
        self.assertIn("repository_name", data["sources"][0])
        migrated_data = migrate(data, "0.4.9")
        # Passes the validation
        new_CloningStrategy(**migrated_data)
        self.assertEqual(migrated_data["sources"][0]["type"], "NCBISequenceSource")
        self.assertEqual(migrated_data["sources"][0]["repository_id"], "X60065.1")
        self.assertNotIn("repository_name", migrated_data["sources"][0])
        self.assertIsNone(migrated_data["sources"][0]["coordinates"])

        with open(os.path.join(test_folder, "migration/v0.4.9/repository_addgene.json"), "r") as f:
            data = json.load(f)
        self.assertIn("repository_id", data["sources"][0])
        self.assertIn("repository_name", data["sources"][0])
        migrated_data = migrate(data, "0.4.9")
        # Passes the validation
        new_CloningStrategy(**migrated_data)
        self.assertEqual(migrated_data["sources"][0]["type"], "AddgeneIdSource")
        self.assertEqual(migrated_data["sources"][0]["repository_id"], "39296")
        self.assertNotIn("repository_name", migrated_data["sources"][0])
        self.assertNotIn("coordinates", migrated_data["sources"][0])

    def test_0_4_6_to_0_4_9_GenomeCoordinatesSource(self):
        from opencloning_linkml.migrations.model_archive.v0_4_9 import CloningStrategy as new_CloningStrategy

        with open(os.path.join(test_folder, "migration/v0.4.9/genome_coordinates.json"), "r") as f:
            data = json.load(f)
        self.assertIn("strand", data["sources"][0])
        self.assertIn("start", data["sources"][0])
        self.assertIn("end", data["sources"][0])
        self.assertIn("strand", data["sources"][1])
        self.assertIn("start", data["sources"][1])
        self.assertIn("end", data["sources"][1])
        migrated_data = migrate(data, "0.4.9")
        # Passes the validation
        new_CloningStrategy(**migrated_data)
        for i in range(2):
            location = "complement(1877189..1877289)" if i == 1 else "1877189..1877289"
            gene_id = 123 if i == 0 else 456
            locus_tag = "blah" if i == 0 else "blah2"
            self.assertEqual(migrated_data["sources"][i]["type"], "GenomeCoordinatesSource")
            self.assertEqual(migrated_data["sources"][i]["coordinates"], location)
            self.assertEqual(migrated_data["sources"][i]["repository_id"], "NC_003424.3")
            self.assertNotIn("repository_name", migrated_data["sources"][i])
            self.assertEqual(migrated_data["sources"][i]["assembly_accession"], "GCF_000002945.2")
            self.assertEqual(migrated_data["sources"][i]["locus_tag"], locus_tag)
            self.assertEqual(migrated_data["sources"][i]["gene_id"], gene_id)

    def test_0_4_6_to_0_4_9_CollectionSource(self):
        from opencloning_linkml.migrations.model_archive.v0_4_9 import CloningStrategy as new_CloningStrategy

        with open(os.path.join(test_folder, "migration/v0.4.9/collection.json"), "r") as f:
            data = json.load(f)
        migrated_data = migrate(data, "0.4.9")
        # Passes the validation
        new_CloningStrategy(**migrated_data)
        self.assertEqual(migrated_data["sources"][0]["type"], "CollectionSource")
        for i in range(2):
            self.assertEqual(migrated_data["sources"][0]["options"][i]["source"]["type"], "AddgeneIdSource")
            self.assertNotIn("repository_name", migrated_data["sources"][0]["options"][i]["source"])

    def test_migrate_to_latest(self):
        """Every example file migrates to the current model when no target version is given."""
        from opencloning_linkml.datamodel import CloningStrategy
        from opencloning_linkml._version import __version__

        files = glob.glob(os.path.join(test_folder, "migration/**/*.json"), recursive=True)
        self.assertGreater(len(files), 0)
        for file in files:
            with self.subTest(file=os.path.relpath(file, test_folder)):
                with open(file, "r") as f:
                    data = json.load(f)
                migrated_data = migrate(data)
                CloningStrategy.model_validate(migrated_data)
                self.assertEqual(migrated_data["schema_version"], __version__)
                # Migrating again is a no-op
                self.assertIsNone(migrate(migrated_data))

    def test_newer_version_than_target(self):
        with open(os.path.join(test_folder, "migration/v0.4.9/collection.json"), "r") as f:
            data = json.load(f)
        data["schema_version"] = "0.4.9"
        with self.assertRaises(ValueError) as context:
            migrate(data, "0.4.6")
        self.assertIn("newer than the target version", str(context.exception))

    def test_annotation_source_removed_from_model(self):
        from pydantic import ValidationError

        from opencloning_linkml.datamodel import CloningStrategy

        with open(os.path.join(test_folder, "migration/v1.0.0/plannotate_uploaded_file.json"), "r") as f:
            data = json.load(f)
        self.assertIn("AnnotationSource", [s["type"] for s in data["sources"]])
        with self.assertRaises(ValidationError):
            CloningStrategy.model_validate(data)

    def test_0_4_9_to_2_0_0_AnnotationSource(self):
        # File: sequence 1 (UploadedFileSource 1) -> AnnotationSource 2 -> sequence 2 -> ReverseComplementSource 5
        # After migration: the annotated sequence becomes the output of UploadedFileSource 1 (so it takes id 1),
        # the unannotated sequence 1 and AnnotationSource 2 are dropped, and ReverseComplementSource 5 takes
        # sequence 1 as input.
        from opencloning_linkml.migrations.model_archive.v2_0_0 import CloningStrategy as new_CloningStrategy

        with open(os.path.join(test_folder, "migration/v1.0.0/plannotate_uploaded_file.json"), "r") as f:
            data = json.load(f)
        annotated_file_content = next(s["file_content"] for s in data["sequences"] if s["id"] == 2)
        reverse_complement_file_content = next(s["file_content"] for s in data["sequences"] if s["id"] == 5)

        migrated_data = migrate(data, "2.0.0")
        # Passes the validation
        new_CloningStrategy.model_validate(migrated_data)
        self.assertEqual(migrated_data["schema_version"], "2.0.0")

        sources = {s["id"]: s for s in migrated_data["sources"]}
        sequences = {s["id"]: s for s in migrated_data["sequences"]}
        self.assertEqual(sorted(sources), [1, 5])
        self.assertEqual(sorted(sequences), [1, 5])
        self.assertNotIn("AnnotationSource", [s["type"] for s in migrated_data["sources"]])

        # The original source is kept as it was
        self.assertEqual(sources[1]["type"], "UploadedFileSource")
        self.assertEqual(sources[1]["input"], [])
        self.assertEqual(sources[1]["file_name"], "pFA6a-kanMX6.fasta")

        # Its output is now the annotated sequence
        # with the ids of the hits as db_xrefs
        self.assertEqual(
            added_db_xrefs(annotated_file_content, sequences[1]["file_content"]),
            {
                "ncRNA [648:753](+)": ["RFAM:RF00106"],
                "CDS [2373:2463](+)": ["UniProtKB/Swiss-Prot:Q75BD5"],
            },
        )

        # Sources that used the annotated sequence now point to the original id
        self.assertEqual(sources[5]["type"], "ReverseComplementSource")
        self.assertEqual(sources[5]["input"], [{"type": "SourceInput", "sequence": 1}])
        self.assertEqual(sequences[5]["file_content"], reverse_complement_file_content)

        # Data from 0.4.9 (no 0.4.9 -> 1.0.0 step) also goes through this migration
        data["schema_version"] = "0.4.9"
        self.assertEqual(migrate(data, "2.0.0"), migrated_data)

    def test_0_4_9_to_2_0_0_chained_AnnotationSource(self):
        # Sequence 1 annotated twice (2, then 3). Sequence 2 is used by source 4, sequence 3 has a file
        # and the last annotation has an output_name. Everything should point to sequence 1, which has
        # the content of sequence 3.
        from opencloning_linkml.migrations.model_archive.v2_0_0 import CloningStrategy as new_CloningStrategy

        with open(os.path.join(test_folder, "migration/v1.0.0/plannotate_uploaded_file.json"), "r") as f:
            example = json.load(f)
        uploaded_source = next(s for s in example["sources"] if s["type"] == "UploadedFileSource")
        annotation_source = next(s for s in example["sources"] if s["type"] == "AnnotationSource")
        reverse_complement_source = next(s for s in example["sources"] if s["type"] == "ReverseComplementSource")
        sequence = example["sequences"][0]

        data = {
            "schema_version": "1.0.0",
            "sequences": [{**sequence, "id": i, "file_content": f"content {i}"} for i in range(1, 5)],
            "sources": [
                uploaded_source,
                {**annotation_source, "id": 2, "input": [{"type": "SourceInput", "sequence": 1}]},
                {
                    **annotation_source,
                    "id": 3,
                    "input": [{"type": "SourceInput", "sequence": 2}],
                    "output_name": "annotated",
                },
                {**reverse_complement_source, "id": 4, "input": [{"type": "SourceInput", "sequence": 2}]},
            ],
            "primers": [],
            "files": [
                {"type": "AssociatedFile", "sequence_id": 3, "file_name": "seq.ab1", "file_type": "Sequencing file"}
            ],
        }

        migrated_data = migrate(data, "2.0.0")
        new_CloningStrategy.model_validate(migrated_data)
        sources = {s["id"]: s for s in migrated_data["sources"]}
        sequences = {s["id"]: s for s in migrated_data["sequences"]}
        self.assertEqual(sorted(sources), [1, 4])
        self.assertEqual(sorted(sequences), [1, 4])
        self.assertEqual(sequences[1]["file_content"], "content 3")
        self.assertEqual(sequences[4]["file_content"], "content 4")
        self.assertEqual(sources[1]["output_name"], "annotated")
        self.assertEqual(sources[4]["input"], [{"type": "SourceInput", "sequence": 1}])
        self.assertEqual(migrated_data["files"][0]["sequence_id"], 1)

    def test_0_4_9_to_2_0_0_AnnotationSource_database_id_and_output_name(self):
        # UploadedFileSource 1 -> AnnotationSource 2. The kept sequence has the annotated content, so it takes
        # the database_id and output_name of the annotation, and those of the input source only when the
        # annotation has none (in OpenCloning with eLabFTW, both sequences can be saved as separate entries).
        from opencloning_linkml.migrations.model_archive.v2_0_0 import CloningStrategy as new_CloningStrategy

        def genbank(name: str) -> str:
            return f"LOCUS       {name}                 4 bp    DNA     linear   SYN 01-DEC-2026\nORIGIN\n        1 acgt\n//\n"

        def strategy(parent: dict, annotation: dict) -> dict:
            sequence = {"type": "TextFileSequence", "sequence_file_format": "genbank"}
            return {
                "schema_version": "1.0.0",
                "sequences": [
                    {**sequence, "id": 1, "file_content": genbank("parent")},
                    {**sequence, "id": 2, "file_content": genbank("annotated")},
                ],
                "sources": [
                    {
                        "id": 1,
                        "type": "UploadedFileSource",
                        "input": [],
                        "file_name": "a.gb",
                        "sequence_file_format": "genbank",
                        **parent,
                    },
                    {
                        "id": 2,
                        "type": "AnnotationSource",
                        "input": [{"type": "SourceInput", "sequence": 1}],
                        # An empty report adds no db_xref, so Biopython is not needed
                        "annotation_tool": "plannotate",
                        "annotation_report": [],
                        **annotation,
                    },
                ],
                "primers": [],
            }

        for parent, annotation, expected in [
            # Both set: the annotation's
            (
                {"database_id": 10, "output_name": "parent"},
                {"database_id": 20, "output_name": "annotated"},
                {"database_id": 20, "output_name": "annotated"},
            ),
            # Only the parent's
            (
                {"database_id": 10, "output_name": "parent"},
                {"database_id": None, "output_name": None},
                {"database_id": 10, "output_name": "parent"},
            ),
            # Only the annotation's
            (
                {"database_id": None, "output_name": None},
                {"database_id": 20, "output_name": "annotated"},
                {"database_id": 20, "output_name": "annotated"},
            ),
        ]:
            with self.subTest(parent=parent, annotation=annotation):
                migrated_data = migrate(strategy(parent, annotation), "2.0.0")
                new_CloningStrategy.model_validate(migrated_data)
                self.assertEqual([s["id"] for s in migrated_data["sources"]], [1])
                self.assertEqual([s["id"] for s in migrated_data["sequences"]], [1])
                source = migrated_data["sources"][0]
                self.assertEqual(source["type"], "UploadedFileSource")
                self.assertEqual({key: source[key] for key in expected}, expected)
                self.assertEqual(migrated_data["sequences"][0]["file_content"], genbank("annotated"))

    def test_0_4_9_to_2_0_0_AnnotationSource_on_cloning_output(self):
        # The annotated sequence is the output of a cloning step, not an imported sequence:
        # GenomeCoordinatesSource 2 -> PCRSource 3 (primers 8 and 9) -> AnnotationSource 10 (last step).
        # The annotation source is listed first, and the ids are not consecutive.
        # After migration, sequence 3 (output of the PCR) is the annotated sequence.
        from opencloning_linkml.migrations.model_archive.v2_0_0 import CloningStrategy as new_CloningStrategy

        with open(os.path.join(test_folder, "migration/v1.0.0/plannotate_pcr.json"), "r") as f:
            data = json.load(f)
        old_sources = {s["id"]: s for s in data["sources"]}
        old_sequences = {s["id"]: s for s in data["sequences"]}

        migrated_data = migrate(data, "2.0.0")
        new_CloningStrategy.model_validate(migrated_data)

        sources = {s["id"]: s for s in migrated_data["sources"]}
        sequences = {s["id"]: s for s in migrated_data["sequences"]}
        self.assertEqual(sorted(sources), [2, 3])
        self.assertEqual(sorted(sequences), [2, 3])

        # The genome region and the PCR are kept as they were (inputs and output_name included)
        self.assertEqual(sources[2], old_sources[2])
        self.assertEqual(sources[3], old_sources[3])
        self.assertEqual(sources[3]["output_name"], "ase1_CDS")
        self.assertEqual([i["sequence"] for i in sources[3]["input"]], [8, 2, 9])
        self.assertEqual(migrated_data["primers"], data["primers"])

        # The output of the PCR is now the annotated sequence
        self.assertEqual(sequences[2]["file_content"], old_sequences[2]["file_content"])
        self.assertEqual(
            added_db_xrefs(old_sequences[10]["file_content"], sequences[3]["file_content"]),
            {
                "CDS [488:2258](+)": ["UniProtKB/Swiss-Prot:Q9HDY1"],
                "CDS [18:447](+)": ["UniProtKB/Swiss-Prot:Q9HDY1"],
            },
        )

    def test_0_4_9_to_2_0_0_add_db_xrefs(self):
        from opencloning_linkml.migrations.transformations.v0_4_9_to_v2_0_0 import add_db_xrefs

        genbank = "\n".join(
            [
                "LOCUS       test                      10 bp    DNA     circular SYN 01-DEC-2026",
                "FEATURES             Location/Qualifiers",
                "     CDS             complement(join(9..10,1..2))",
                '                     /note="pLannotate"',
                '                     /label="X (fragment)"',
                '                     /database="swissprot"',
                "     CDS             3..5",
                '                     /label="Y"',
                '                     /database="snapgene"',
                "ORIGIN",
                "        1 acgtacgtac",
                "//",
            ]
        )
        report = {
            "sseqid": "P12345",
            "start_location": 8,
            "end_location": 2,
            "strand": -1,
            "database": "swissprot",
            "Feature": "X",
            "Description": "",
        }
        # Spans the origin on the minus strand
        result = add_db_xrefs(genbank, [report])
        self.assertEqual(
            added_db_xrefs(genbank, result),
            {"CDS join{[0:2](-), [8:10](-)}": ["UniProtKB/Swiss-Prot:P12345"]},
        )
        # Applying it again does not duplicate it
        self.assertEqual(add_db_xrefs(result, [report]), result)
        # No db_xref without a matching feature (strand, location, database or label)
        for change in [
            {"strand": 1},
            {"start_location": 7},
            {"database": "Rfam", "Description": "Accession: RF00001 - 5S rRNA"},
            {"Feature": "Z"},
        ]:
            self.assertEqual(add_db_xrefs(genbank, [{**report, **change}]), genbank)
        # Hits from databases without public accessions are skipped
        snapgene_report = {
            **report,
            "start_location": 2,
            "end_location": 5,
            "strand": 1,
            "database": "snapgene",
            "Feature": "Y",
        }
        self.assertEqual(add_db_xrefs(genbank, [snapgene_report]), genbank)
        # Content that is not GenBank is returned as is
        self.assertEqual(add_db_xrefs(">seq\nACGT", [report]), ">seq\nACGT")

    def test_0_4_9_to_2_0_0_without_biopython(self):
        from opencloning_linkml.migrations.transformations.v0_4_9_to_v2_0_0 import add_db_xrefs

        report = {"database": "snapgene", "sseqid": "KanR_(4)", "Description": ""}
        with patch.dict("sys.modules", {"Bio": None}):
            # Not needed when there is no db_xref to add
            self.assertEqual(add_db_xrefs("not used", [report]), "not used")
            with self.assertRaises(ImportError) as context:
                add_db_xrefs("not used", [{**report, "database": "swissprot", "sseqid": "P12345"}])
        self.assertIn("opencloning-linkml[migration]", str(context.exception))

    def test_migration_script(self):

        with tempfile.TemporaryDirectory() as tmp_dir:
            example_file = os.path.join(test_folder, "migration/v0.2.6.1/homologous_recombination.json")
            test_file = os.path.join(tmp_dir, "homologous_recombination.json")
            backup_file = test_file.replace(".json", "_backup.json")
            shutil.copy(example_file, test_file)

            with patch("builtins.print") as mock_print:
                migrate_script_main(test_file, backup=True, target_version="0.4.0")
                mock_print.assert_any_call(f"Original file backed up as {test_file.replace('.json', '_backup.json')}")
                mock_print.assert_any_call(f"Migrated {test_file} to version 0.4.0")

            with open(test_file, "r") as f:
                data = json.load(f)
            self.assertEqual(data["schema_version"], "0.4.0")
            self.assertEqual(data["backend_version"], None)
            self.assertEqual(data["frontend_version"], None)

            # By default, it will backup the original file
            self.assertTrue(os.path.exists(backup_file))

            # A backup file cannot be used as input
            with patch("builtins.print") as mock_print:
                migrate_script_main(backup_file, backup=False, target_version=None)
                mock_print.assert_any_call(f"Skipping {backup_file} because it is a backup file")

            # Clear directory
            for file in os.listdir(tmp_dir):
                os.remove(os.path.join(tmp_dir, file))
            shutil.copy(example_file, test_file)

            # Test that it works with a target version and no backup
            migrate_script_main(test_file, backup=False, target_version="0.2.8")

            with open(test_file, "r") as f:
                data = json.load(f)
            self.assertEqual(data["schema_version"], "0.2.8")
            self.assertFalse(os.path.exists(backup_file))

            # Test that the migration is not done if the target version is the same as the current version
            with patch("builtins.print") as mock_print:
                migrate_script_main(test_file, backup=False, target_version="0.2.8")
                mock_print.assert_any_call(f"No migration needed for {test_file}")

            with open(test_file, "r") as f:
                data = json.load(f)
            self.assertEqual(data["schema_version"], "0.2.8")
            self.assertEqual(data["backend_version"], None)
            self.assertEqual(data["frontend_version"], None)

            # Can migrate from 0.2.8 to 0.2.9
            migrate_script_main(test_file, backup=False, target_version="0.2.9")

            with open(test_file, "r") as f:
                data = json.load(f)
            self.assertEqual(data["schema_version"], "0.2.9")
            self.assertEqual(data["backend_version"], None)
            self.assertEqual(data["frontend_version"], None)

    def test_0_4_9_to_2_0_0_files(self):
        # Files of the annotated sequence (10) are moved to the PCR product (3), keeping their order.
        # A file with the same name as one of sequence 3 gets a suffix.
        from opencloning_linkml.migrations.verification_files import verification_file_renames

        with open(os.path.join(test_folder, "migration/v1.0.0/plannotate_pcr.json"), "r") as f:
            data = json.load(f)

        def sequencing_file(sequence_id, file_name):
            return {
                "type": "SequencingFile",
                "sequence_id": sequence_id,
                "file_name": file_name,
                "file_type": "Sequencing file",
                "alignment": ["ACGT", "ACGT"],
            }

        data["files"] = [
            sequencing_file(3, "pcr_product.ab1"),
            sequencing_file(10, "annotated.ab1"),
            sequencing_file(3, "same_name.ab1"),
            sequencing_file(10, "same_name.ab1"),
            sequencing_file(10, "pcr_product.ab1"),
        ]
        migrated_data = migrate(data, "2.0.0")
        self.assertEqual(
            [(f["sequence_id"], f["file_name"]) for f in migrated_data["files"]],
            [
                (3, "pcr_product.ab1"),
                (3, "annotated.ab1"),
                (3, "same_name.ab1"),
                (3, "same_name_2.ab1"),
                (3, "pcr_product_2.ab1"),
            ],
        )
        # So the files of a zip get distinct names
        self.assertEqual(
            verification_file_renames(data, migrated_data),
            {
                "verification-10-annotated.ab1": "verification-3-annotated.ab1",
                "verification-10-same_name.ab1": "verification-3-same_name_2.ab1",
                "verification-10-pcr_product.ab1": "verification-3-pcr_product_2.ab1",
            },
        )

    def test_migrations_keep_files(self):
        """Migrations never add, remove or reorder associated files (see verification_files.py)."""
        from opencloning_linkml.migrations.verification_files import verification_file_renames

        for file in glob.glob(os.path.join(test_folder, "migration/**/*.json"), recursive=True):
            with self.subTest(file=os.path.relpath(file, test_folder)):
                with open(file, "r") as f:
                    data = json.load(f)
                migrated_data = migrate(data)
                # Raises if the number of files changed
                verification_file_renames(data, migrated_data)
                old_files = data.get("files") or []
                new_files = migrated_data.get("files") or []
                for old_file, new_file in zip(old_files, new_files):
                    self.assertEqual(old_file.get("alignment"), new_file.get("alignment"))

    def test_verification_file_renames_different_number_of_files(self):
        from opencloning_linkml.migrations.verification_files import verification_file_renames

        file = {"sequence_id": 1, "file_name": "a.ab1"}
        with self.assertRaises(ValueError):
            verification_file_renames({"files": [file]}, {"files": []})

    def test_migration_script_zip(self):
        """Zip files from OpenCloning: the cloning strategy is migrated and the verification files renamed."""
        import zipfile

        from opencloning_linkml._version import __version__

        def read_zip(path):
            with zipfile.ZipFile(path) as zip_file:
                return {name: zip_file.read(name) for name in zip_file.namelist()}

        examples = {
            # 0.3.0a0: the sequence with the files gets id 1 instead of 2
            "cloning_strategy_with_sequencing_v0.3.zip": {
                "verification-2-BZO902_13409020_13409020.ab1": "verification-1-BZO902_13409020_13409020.ab1",
                "verification-2-BZO903_13409037_13409037.ab1": "verification-1-BZO903_13409037_13409037.ab1",
                "verification-2-BZO904_13409044_13409044.ab1": "verification-1-BZO904_13409044_13409044.ab1",
            },
            # 0.4.4: the ids do not change
            "3seqs_with_sequencing_v0.4.4.zip": {},
        }
        for example, expected_renames in examples.items():
            with self.subTest(example=example), tempfile.TemporaryDirectory() as tmp_dir:
                zip_path = os.path.join(tmp_dir, "strategy.zip")
                shutil.copy(os.path.join(test_folder, "migration/zip", example), zip_path)
                # Entries in subfolders (e.g. added by Mac) are copied as they are
                with zipfile.ZipFile(zip_path, "a") as zip_file:
                    zip_file.writestr("__MACOSX/._cloning_strategy.json", b"mac metadata")
                original_entries = read_zip(zip_path)
                json_name = next(name for name in original_entries if name.endswith(".json"))

                with patch("builtins.print") as mock_print:
                    migrate_script_main(zip_path, backup=True, target_version=None)
                    mock_print.assert_any_call(f"Migrated {zip_path} to version {__version__}")

                # The backup is the original zip, and no temporary files are left
                self.assertEqual(read_zip(os.path.join(tmp_dir, "strategy_backup.zip")), original_entries)
                self.assertEqual(sorted(os.listdir(tmp_dir)), ["strategy.zip", "strategy_backup.zip"])

                migrated_entries = read_zip(zip_path)
                migrated_data = json.loads(migrated_entries.pop(json_name))
                self.assertEqual(migrated_data["schema_version"], __version__)
                # The verification files match the migrated cloning strategy, with the same content
                expected_entries = {
                    expected_renames.get(name, name): content
                    for name, content in original_entries.items()
                    if name != json_name
                }
                self.assertEqual(migrated_entries, expected_entries)
                self.assertEqual(
                    sorted(f"verification-{f['sequence_id']}-{f['file_name']}" for f in migrated_data["files"]),
                    sorted(name for name in migrated_entries if name.startswith("verification-")),
                )

                # Migrating again does nothing, and backups are skipped
                backup_path = os.path.join(tmp_dir, "strategy_backup.zip")
                with patch("builtins.print") as mock_print:
                    migrate_script_main(zip_path, backup=True, target_version=None)
                    mock_print.assert_any_call(f"No migration needed for {zip_path}")
                    migrate_script_main(backup_path, backup=True, target_version=None)
                    mock_print.assert_any_call(f"Skipping {backup_path} because it is a backup file")

    def test_migration_script_invalid_zip(self):
        """Zip files that OpenCloning would not load are not migrated, and are left untouched."""
        examples = {
            "zip_no_json.zip": "exactly one .json file",
            "zip_missing_files.zip": "File verification-2-BZO904_13409044_13409044.ab1 not found in zip.",
            "zip_extra_files.zip": "File verification-2-BZO902_13409020_13409020.ab1 found in zip but not in cloning strategy.",
        }
        for example, message in examples.items():
            with self.subTest(example=example), tempfile.TemporaryDirectory() as tmp_dir:
                zip_path = os.path.join(tmp_dir, "strategy.zip")
                shutil.copy(os.path.join(test_folder, "migration/zip", example), zip_path)
                with open(zip_path, "rb") as f:
                    original_bytes = f.read()
                with self.assertRaises(ValueError) as context:
                    migrate_script_main(zip_path, backup=True, target_version=None)
                self.assertIn(message, str(context.exception))
                # The original is untouched, and no backup or temporary file is written
                with open(zip_path, "rb") as f:
                    self.assertEqual(f.read(), original_bytes)
                self.assertEqual(os.listdir(tmp_dir), ["strategy.zip"])
