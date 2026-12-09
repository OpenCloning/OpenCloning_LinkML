# Changelog

Changes to the OpenCloning LinkML model (`opencloning-linkml` on PyPI). The version of the package is the version of
the schema. Cloning strategies saved with an older version can be migrated to the latest one (see the README).
Releases are git tags; the format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [2.0.2] - Unreleased

### Fixed

- Migration from 0.4.9 / 1.0.0: when an `AnnotationSource` is removed, the source of its input takes the
  `database_id` and `output_name` of the annotation, and keeps its own only when the annotation has none. Before, the
  input's were kept, so a sequence whose input and annotated versions were saved as separate database entries (e.g. in
  eLabFTW) lost the id of the annotated entry, and the migrated sequence pointed to the entry of the unannotated one.

## [2.0.1] - 2026-12-02

### Fixed

- `Source` and `Sequence` are no longer abstract, so that they are accepted again in `CloningStrategy.sources`,
  `CloningStrategy.sequences` and `CollectionOption.source`, as in 1.x. In 2.0.0 the pydantic model was generated with
  a newer linkml, which leaves abstract classes out of these unions, so strategies with a generic `Source` (e.g. a step
  of a template, or the sources that pydna writes for steps it does not model) could not be loaded or migrated. The
  archived 2.0.0 model used by the 0.4.9 -> 2.0.0 migration has the same fix.

## [2.0.0] - 2026-12-01

### Removed

- **Breaking**: `AnnotationSource`, `AnnotationReport`, `PlannotateAnnotationReport` and the `AnnotationTool` enum
  (added in 0.1.10). pLannotate writes its results as features of the annotated sequence, so annotating a sequence is
  no longer a separate step in the cloning strategy. Code that imports these classes must be updated.
- Support for Python 3.10.

### Added

- Migration from 0.4.9 / 1.0.0: each `AnnotationSource` is removed and the annotated sequence takes the place of its
  input sequence (so it becomes the output of the source of the input). Sources and associated files that used the
  annotated sequence use the input sequence instead. The ids of swissprot and Rfam hits, which pLannotate does not
  write in the GenBank file, are added to their features as `db_xref` (`UniProtKB/Swiss-Prot:...`, `RFAM:...`).
- `migration` extra (`pip install 'opencloning-linkml[migration]'`) with Biopython, needed to migrate sequences
  annotated with pLannotate.
- The `migrate` command takes zip files exported from OpenCloning: the cloning strategy is migrated and its sequencing
  files (`verification-{sequence_id}-{file_name}`) are renamed accordingly.

### Changed

- `migrate()` without a target version applies all migrations, also in development versions of the package.
- `migrate()` raises a `ValueError` when the data is newer than the target version.
- The archived models used in migrations no longer include the LinkML metadata (`just archive-model`).
- Development tooling: uv and just instead of Poetry and Make, ruff for linting and formatting, new documentation
  site, and the project template is tracked with linkml-project-copier. The generated files in `project/` were
  regenerated with linkml 1.12.1.

## [1.0.0] - 2026-03-05

### Added

- `Recombinase` (a recombinase and its two recognition sites) and `RecombinaseSource`, for sequences produced by
  recombination with one or more recombinases.

## [0.4.9] - 2025-12-06

### Added

- `NCBISequenceSource`, for sequences from NCBI (accession in `repository_id`, optional `coordinates`).
- `ManuallyTypedSequence`, which holds the typed sequence, its overhangs and whether it is circular.

### Changed

- **Breaking**: `GenomeCoordinatesSource` is an `NCBISequenceSource`: `start`, `end`, `strand` and
  `sequence_accession` are replaced by `coordinates` (a GenBank location) and `repository_id`.
- **Breaking**: `RepositoryIdSource` no longer has `repository_name` (the type of the source tells the repository), and
  the `RepositoryName` enum is removed. GenBank `RepositoryIdSource`s become `NCBISequenceSource`s.
- **Breaking**: `ManuallyTypedSource` no longer has `user_input`, `circular` or overhangs (see `ManuallyTypedSequence`).
- Migration from 0.4.6 for all of the above.

## [0.4.8] - 2025-11-27

### Changed

- Stricter validation of repository ids, and iGEM sequence file urls must point to a `.gb` file.

## [0.4.7] - 2025-11-27

### Changed

- `SEVASource.sequence_file_url` is no longer required.

## [0.4.6] - 2025-11-17

### Fixed

- Migration that removes the `output` field that the frontend incorrectly set in `UploadedFileSource`.

## [0.4.5] - 2025-10-20

### Changed

- The `input` of sources defaults to an empty list in the Python model.

## [0.4.4] - 2025-10-03

### Added

- `OpenDNACollectionsSource`, for sequences from Open DNA Collections.

## [0.4.1] - [0.4.3] - 2025-07-04 to 2025-07-11

### Fixed

- Migration to 0.4.0: the ids of associated files are remapped, and templates are migrated correctly.

## [0.4.0] - 2025-07-03

### Changed

- **Breaking**: new linking between sources and sequences. Sources list their inputs in `input` (`SourceInput`, of
  which `AssemblyFragment` is a subclass), and the output of a source is the sequence with the same id as the source
  (the `output` field is removed). `AssemblySource.assembly`, `CRISPRSource.guides` and the oligos of
  `OligoHybridizationSource` are now inputs. The migration renumbers sources and sequences.

## [0.3.0] - 2025-06-03

### Fixed

- Zero-length locations are supported when converting coordinates in migrations.

## [0.2.10] - [0.2.12] - 2025-05-26 to 2025-05-29

### Changed

- Improvements to the migration functions; migrations go to the latest version by default.

## [0.2.9] - 2025-05-22

### Changed

- **Breaking**: locations are strings in GenBank format (e.g. `1..100`) instead of `SimpleSequenceLocation`, in
  `AssemblyFragment` and `UploadedFileSource.coordinates`. Migration from 0.2.8.

## [0.2.8] - 2025-05-22

### Added

- `schema_version`, `backend_version` and `frontend_version` in `CloningStrategy`.
- Migrations of older cloning strategies (from 0.2.6.1).

## [0.2.7.1] - 2025-05-07

### Added

- Bioschemas and schema.org URIs for classes and slots.

## [0.2.7] - 2025-05-01

### Changed

- The URI of the schema is https://opencloning.github.io/OpenCloning_LinkML.

## [0.2.6.1] - 2025-04-23

### Added

- `UploadedFileSource.coordinates`, to take a region of the sequence in the file.

## [0.2.6] - 2025-04-23

### Added

- `InVivoAssemblySource` and `CreLoxRecombinationSource`.

## [0.2.5.2] - 2025-03-21

### Changed

- **Breaking**: `AddGene` is written `Addgene` (`AddgeneIdSource`, `AddgeneSequenceType`, `AddgenePlasmid`).

## [0.2.5.1] - 2025-02-24

### Added

- `DatabaseSource`, for sequences identified by a database id.

## [0.2.5] - 2025-02-24

### Added

- `database_id` in sources and primers.

## [0.2.4] - 2025-02-19

### Changed

- The associated file type `Sanger sequencing` is renamed to `Sequencing file`.

## [0.2.3] - 2025-02-14

### Added

- `SEVASource`, for plasmids from SEVA.

## [0.2.2] - 2025-02-13

### Added

- `ReverseComplementSource`.

## [0.2.1] - 2025-02-06

### Added

- `WekWikGeneIdSource`, for plasmids from WeKwikGene.

## [0.2] - 2025-02-04

### Changed

- **Breaking**: the project is renamed from ShareYourCloning to OpenCloning (package `opencloning-linkml`, module
  `opencloning_linkml`).

## [0.1.12] - 2025-01-31

### Added

- `files` in `CloningStrategy` (`AssociatedFile`, `SequencingFile` with the alignment of a sequencing read).
- Templates (`TemplateSequence`) and `CollectionSource`, to pick a sequence from a collection of options.

### Changed

- `AssemblySource.assembly` and `CloningStrategy.description` are optional.

## [0.1.11] - 2024-12-10

### Added

- `IGEMSource`, for parts from the iGEM registry.

## [0.1.10] - 2024-11-26

### Added

- `AnnotationSource`, to annotate sequences with pLannotate (removed in 2.0.0).

## [0.1.9] - 2024-11-22

### Added

- `InFusionSource`, and `PCRSource.add_primer_features`.

## [0.1.8] - 2024-11-08

### Added

- `GatewaySource`, for Gateway BP and LR reactions.

## [0.1.7] - 2024-10-31

### Added

- `EuroscarfSource`, for plasmids from Euroscarf.

## [0.1.6] - 2024-10-29

### Added

- `OverlapExtensionPCRLigationSource` and `SnapGenePlasmidSource`.

### Changed

- **Breaking**: new representation of assemblies, `AssemblyFragment` replaces `AssemblyJoin` and
  `AssemblyJoinComponent`.

## [0.1.5.10] - 2024-08-05

### Changed

- **Breaking**: new PCR model, `PCRSource` no longer has `forward_primer` and `reverse_primer`.

## [0.1.5.8] - [0.1.5.9] - 2024-07-31

### Added

- `BenchlingUrlSource`, and `output_name` in sources to name the sequence they produce.

## [0.1.5.6] - [0.1.5.7] - 2024-07-09

### Changed

- A `name` was added to sequences in 0.1.5.6 and removed in 0.1.5.7, in favour of `output_name` in sources (0.1.5.8).

## [0.1.5.4] - [0.1.5.5] - 2024-06-12

### Added

- `UploadedFileSource.circularize`, and EMBL as a sequence file format.

## [0.1.5] - [0.1.5.3] - 2024-05-08 to 2024-05-09

### Fixed

- `CloningStrategy` lists are inlined; changes to the release workflow.

## [0.1.4] - 2024-05-08

### Changed

- `AssemblyJoin` has `left` and `right` components.

## [0.1.3] - 2024-05-08

### Added

- `AddGeneIdSource` and `CRISPRSource`, and overhangs in `ManuallyTypedSource`.

## [0.1.0] - [0.1.2] - 2024-04-24

### Added

- First versions of the model (as ShareYourCloning LinkML): sequences, primers, cloning strategies and sources for
  sequences typed by hand, uploaded from files, from repositories and genome coordinates, PCR, restriction digestion,
  ligation, assemblies (Gibson, homologous recombination, restriction and ligation), oligo hybridization and polymerase
  extension.
