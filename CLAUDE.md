# CLAUDE.md

LinkML data model for [OpenCloning](https://opencloning.org/). The pydantic models generated from it are used by the
OpenCloning backend and frontend, which live in the [OpenCloning/OpenCloning](https://github.com/OpenCloning/OpenCloning)
monorepo (`python/` and `js/`). When a change here affects how they read or migrate data, check how they do it there
(it is a public repository that can be cloned read-only).

## Model and generated files

- The source of truth is `src/opencloning_linkml/schema/opencloning_linkml.yaml`. Do not edit generated files by hand:
  `src/opencloning_linkml/datamodel/_models.py` and everything in `project/` come from `just gen-project` (which also
  runs `modify_input_default.py`). Customisations of the generated classes go in `datamodel/models.py`.
- Regenerating with the linkml version in `uv.lock` can change many lines of `project/` (e.g. OWL/SHACL ordering,
  GraphQL `Int`) that are unrelated to the schema change. That is expected; mention it in the PR.
- linkml 1.12 (unlike the version 1.x was generated with) leaves abstract classes out of the `Union` of a slot whose
  range is that class. `Source` and `Sequence` are not abstract because strategies use them as such (2.0.0 broke this).
  Before making a class abstract, or upgrading linkml, compare the field types of the regenerated `_models.py` with
  those of the last release.
- The output of a source has the same id as the source (sequence `n` is made by source `n`). Primers share the id space
  and are referenced as source inputs too (e.g. the primers of a `PCRSource`).

- Add an entry to `CHANGELOG.md` for every change to the model or the migrations (mark breaking changes).

## Tooling

- `uv` and `just` (`uv tool install rust-just`): an old system `just` fails to parse the justfile. If it does, run the
  commands of the recipe with `uv run` directly.
- Tests: `uv run pytest`. Lint: `uv run ruff check` / `uv run ruff format` (also as pre-commit hooks). `ruff check .`
  and `linkml-lint` report pre-existing errors: only fix the ones in code you touch.
- The package version comes from git tags (`uv-dynamic-versioning`). Without tags (shallow clone) it is
  `0.0.0.postN...`, and the tests that depend on it fail: run `git fetch --tags` and reinstall
  (`uv sync --reinstall-package opencloning-linkml`).
- Every `.json` under `src/data/` (examples and templates) must validate with the current model (`tests/test_data.py`).
  When the model changes, update them too (for the templates, `just migrate-templates X.Y.Z`: pass the version,
  the default of the recipe may be outdated).

## Migrations

See the README for the steps to add one. Things that are not obvious:

- `MIGRATIONS` in `migrations/__init__.py` lists steps `(start, end, function)`. A step applies to data whose version is
  in `[start, end)`. Releases that did not need a migration have no step, so a new step must start at the end of the
  previous one (e.g. `0.4.9 -> 2.0.0`, since 1.0.0 only added classes), not at the previous release.
- `migrate(data)` without a target version (what the backend calls, in
  `python/packages/opencloning/src/opencloning/utils.py`) applies every step, so that development builds (version
  `X.Y.Z.postN.devM`, older than the last step) also migrate.
- Archive models with `just archive-model X.Y.Z`. The archive of a released version is generated from the
  `_models.py` of its git tag. Exception: `v2_0_0.py` was regenerated with the 2.0.1 fix (generic `Source` and
  `Sequence` accepted), so that the 0.4.9 -> 2.0.0 step does not reject them.
- Each migration has tests with real files in `tests/migration/vX.Y.Z/` (by the version they were saved with).
  `test_migrate_to_latest` and `test_migrations_keep_files` run on all of them.
- **Associated files** (`files`, e.g. sequencing files): a migration may change their `sequence_id` and `file_name`,
  but must never add, remove or reorder them. Entries before and after a migration are matched by position, by the
  frontend (`updateVerificationFileNames`) and by the zip migration here (`migrations/verification_files.py`).
  In zip files they are named `verification-{sequence_id}-{file_name}`, so two files of the same sequence must not
  have the same name.
- `python -m opencloning_linkml.migrations.migrate` takes `.json` and `.zip` files (OpenCloning exports).

## Dependencies

- Runtime dependencies are kept minimal (`pydantic`, `packaging`): what is only needed for migrations goes in the
  `migration` extra (Biopython), imported lazily with an error that says how to install it. The `dev` group includes
  the extra.
- Use Biopython for anything that reads or changes sequence files or their features (e.g. GenBank), not text editing.

## Annotations (pLannotate)

- `AnnotationSource` was removed (2.0.0): pLannotate writes its results as features of the annotated sequence, so the
  annotated sequence takes the place of its input. Its output only has pLannotate's features (those that the input
  already had are not kept); this is accepted, and a frontend option to keep them is planned.
- pLannotate's GenBank features have `label`, `database`, `identity`, `match_length`, `fragment` and `other`, but not
  the id of the hit. Of its databases, only swissprot (UniProt accession) and Rfam (accession in the description) have
  public ids, kept as `db_xref`; snapgene and fpbase ids are internal names.

## Git and PRs

- Rebase on the base branch, do not merge it into a feature branch.
- For a change that is better reviewed on its own, open a separate PR whose base is the feature branch (stacked PRs).
