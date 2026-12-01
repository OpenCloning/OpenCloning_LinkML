## Project-specific just recipes. This is imported by the main justfile.

# Overriding recipes from the root justfile by adding a recipe with the same
# name in this file is not possible until a known issue in just is fixed,
# https://github.com/casey/just/issues/2540

# Migrate the template files in src/data/templates to a given schema version
[group('opencloning')]
migrate-templates target_version="0.4.9":
  rm -f src/data/templates/*/templates/*backup.json
  uv run python -m opencloning_linkml.migrations.migrate --target-version {{target_version}} src/data/templates/*/templates/*.json
  rm -f src/data/templates/*/templates/*backup.json

# Download the processed templates from OpenCloning/OpenCloning-submission into src/data/templates
[group('opencloning')]
get-test-data:
  uv run python get_test_data.py

# Generate a single self-contained merged LinkML YAML with all imports resolved
[group('model development - extended')]
gen-merged-schema:
  mkdir -p {{dest}}/linkml
  uv run gen-linkml --mergeimports -o {{dest}}/linkml/{{schema_name}}.merged.linkml.yaml {{source_schema_path}}

# Archive the current pydantic model (without LinkML metadata) for migrations, e.g. `just archive-model 0.5.0`
[group('opencloning')]
archive-model version:
  uv run python strip_model_metadata.py {{pymodel}}/_models.py src/{{schema_name}}/migrations/model_archive/v{{replace(version, ".", "_")}}.py
  uv run ruff format src/{{schema_name}}/migrations/model_archive/v{{replace(version, ".", "_")}}.py
