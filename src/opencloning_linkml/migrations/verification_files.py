"""
Migration of the files associated with the sequences of a cloning strategy (e.g. sequencing files).

In a zip file exported from OpenCloning, the cloning strategy (a single .json file) is next to the
associated files, named ``verification-{sequence_id}-{file_name}`` after their entry in the ``files``
of the cloning strategy.

Migrations may change the ``sequence_id`` and ``file_name`` of the entries in ``files``, but must
never add, remove or reorder them: the entries before and after a migration are matched by their
position. This is also how the OpenCloning frontend renames the files of a zip after the backend
migrates its cloning strategy (``updateVerificationFileNames``).
"""

import json
import re
import zipfile
from typing import Any

from . import migrate

VERIFICATION_FILE_PATTERN = re.compile(r"^verification-\d+-")


def verification_file_name(file: dict[str, Any]) -> str:
    """The name of an associated file in an OpenCloning zip file."""
    return f"verification-{file['sequence_id']}-{file['file_name']}"


def verification_file_renames(old_data: dict[str, Any], new_data: dict[str, Any]) -> dict[str, str]:
    """
    The verification files whose name changes with a migration, as {old name: new name}.

    Raises:
        ValueError: If the migration added or removed entries of ``files``.
    """
    old_files = old_data.get("files") or []
    new_files = new_data.get("files") or []
    if len(old_files) != len(new_files):
        raise ValueError(
            f"The migration changed the number of associated files ({len(old_files)} -> {len(new_files)})"
        )
    renames = {}
    for old_file, new_file in zip(old_files, new_files, strict=True):
        old_name, new_name = verification_file_name(old_file), verification_file_name(new_file)
        if old_name != new_name:
            renames[old_name] = new_name
    return renames


def check_verification_files(data: dict[str, Any], zip_file_names: list[str]) -> None:
    """Raise a ValueError if the verification files of a zip do not match the files of its cloning strategy."""
    expected = [verification_file_name(f) for f in data.get("files") or []]
    present = [name for name in zip_file_names if "/" not in name and VERIFICATION_FILE_PATTERN.match(name)]
    for name in expected:
        if name not in present:
            raise ValueError(f"File {name} not found in zip.")
    for name in present:
        if name not in expected:
            raise ValueError(f"File {name} found in zip but not in cloning strategy.")


def migrate_zip(input_path: str, output_path: str, target_version: str | None = None) -> dict[str, Any] | None:
    """
    Migrate an OpenCloning zip file: the cloning strategy and the names of its verification files.

    Other entries (e.g. in subfolders) are copied as they are. ``output_path`` can be the same as
    ``input_path``, the zip is read in full before writing it.

    Returns:
        The migrated cloning strategy, or None if no migration was needed (and nothing is written).

    Raises:
        ValueError: If the zip does not contain exactly one .json file in its root folder, or its
            verification files do not match the files of the cloning strategy.
    """
    with zipfile.ZipFile(input_path) as zip_in:
        entries = [(info, zip_in.read(info)) for info in zip_in.infolist()]

    # Like the frontend, only the root folder is considered (e.g. Mac adds __MACOSX/...)
    json_entries = [(i, c) for i, c in entries if "/" not in i.filename and i.filename.endswith(".json")]
    if len(json_entries) != 1:
        raise ValueError(f"The zip file must contain exactly one .json file, found {len(json_entries)}")
    json_info, json_content = json_entries[0]

    data = json.loads(json_content)
    check_verification_files(data, [info.filename for info, _ in entries])

    migrated_data = migrate(data, target_version)
    if migrated_data is None:
        return None
    renames = verification_file_renames(data, migrated_data)

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zip_out:
        for info, content in entries:
            if info.filename == json_info.filename:
                content = json.dumps(migrated_data, indent=2).encode()
            elif "/" not in info.filename and VERIFICATION_FILE_PATTERN.match(info.filename):
                info.filename = renames.get(info.filename, info.filename)
            zip_out.writestr(info, content)
    return migrated_data
