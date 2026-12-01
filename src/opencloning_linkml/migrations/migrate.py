import json
import os
import shutil

from .__init__ import migrate
from .verification_files import migrate_zip


def main(input_file: str, backup, target_version):
    name, extension = os.path.splitext(input_file)
    if name.endswith("_backup"):
        print(f"Skipping {input_file} because it is a backup file")
        return

    if extension == ".zip":
        # Write to a temporary file, so that the original is not modified if the migration fails
        temp_file = name + "_migrating.zip"
        try:
            migrated_data = migrate_zip(input_file, temp_file, target_version)
        except Exception:
            if os.path.exists(temp_file):
                os.remove(temp_file)
            raise
    else:
        with open(input_file, "r") as f:
            data = json.load(f)
        migrated_data = migrate(data, target_version)

    if migrated_data is None:
        print(f"No migration needed for {input_file}")
        return

    # Create a backup of the original file
    if backup:
        input_file_old = name + "_backup" + extension
        shutil.copy2(input_file, input_file_old)
        print(f"Original file backed up as {input_file_old}")

    # Write migrated data back to the same file
    if extension == ".zip":
        os.replace(temp_file, input_file)
    else:
        with open(input_file, "w") as f:
            json.dump(migrated_data, f, indent=2)

    print(f"Migrated {input_file} to version {migrated_data['schema_version']}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Migrate cloning strategies (.json, or .zip files with their associated files) to a target schema version."
    )
    parser.add_argument("input_files", nargs="+", help="Input .json or .zip files to migrate")
    parser.add_argument("--target-version", default=None, help="Target schema version (optional)")
    parser.add_argument("--no-backup", default=False, help="Do not backup the original file", action="store_true")

    args = parser.parse_args()

    for input_file in args.input_files:
        main(input_file, not args.no_backup, args.target_version)
