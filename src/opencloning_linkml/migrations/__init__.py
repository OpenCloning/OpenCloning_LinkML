import copy
from collections.abc import Callable
from typing import Any

from packaging.version import Version

from .._version import __version__
from ..datamodel import CloningStrategy
from .transformations.v0_2_6_1_to_v_0_2_8 import migrate_0_2_6_1_to_0_2_8
from .transformations.v0_2_8_to_v0_2_9 import migrate_0_2_8_to_0_2_9
from .transformations.v0_2_9_to_v_0_4_0 import migrate_0_2_9_to_0_4_0
from .transformations.v0_4_0_to_v0_4_6 import migrate_0_4_0_to_0_4_6
from .transformations.v0_4_6_to_v0_4_9 import migrate_0_4_6_to_0_4_9
from .transformations.v0_4_9_to_v2_0_0 import migrate_0_4_9_to_2_0_0

# Version assumed for data without a "schema_version" field (it was added in 0.2.8)
DEFAULT_SCHEMA_VERSION = "0.2.6.1"

MigrationStep = tuple[str, str, Callable[[dict], dict]]

# Migration steps (start_version, end_version, function), sorted by version.
# A step applies to data whose version is in [start_version, end_version), so data
# saved with a release in between (e.g. 0.4.8) goes through the 0.4.6 -> 0.4.9 step.
MIGRATIONS: list[MigrationStep] = [
    ("0.2.6.1", "0.2.8", migrate_0_2_6_1_to_0_2_8),
    ("0.2.8", "0.2.9", migrate_0_2_8_to_0_2_9),
    ("0.2.9", "0.4.0", migrate_0_2_9_to_0_4_0),
    ("0.4.0", "0.4.6", migrate_0_4_0_to_0_4_6),
    ("0.4.6", "0.4.9", migrate_0_4_6_to_0_4_9),
    ("0.4.9", "2.0.0", migrate_0_4_9_to_2_0_0),
]


def migrate(data: dict[str, Any], target_version: str | None = None) -> dict[str, Any] | None:
    """
    Migrate data from its current version to the target version.

    Args:
        data: Data to migrate (its version is read from the "schema_version" field)
        target_version: Target version (defaults to the version of this package, in which
            case all migration steps are applied and the result is validated against the current model)

    Returns:
        Migrated data dictionary, or None if the data is already at the target version.

    Raises:
        ValueError: If the data is at a newer version than the target version.
    """
    use_latest = target_version is None
    if use_latest:
        target_version = __version__

    current_version = data.get("schema_version") or DEFAULT_SCHEMA_VERSION

    if current_version == target_version:
        return None

    if Version(current_version) > Version(target_version):
        raise ValueError(
            f"Data is at schema version {current_version}, newer than the target version {target_version}. "
            "Migrating to an older version is not supported."
        )

    result = copy.deepcopy(data)
    for start_version, end_version, migration_func in MIGRATIONS:
        # When migrating to the latest version, all steps apply, also when the package version
        # is a development version older than the last step (e.g. 1.0.0.post5.dev0 before 2.0.0 is released)
        if not use_latest and Version(end_version) > Version(target_version):
            break
        if Version(start_version) <= Version(current_version) < Version(end_version):
            result = migration_func(result)
            result["schema_version"] = current_version = end_version

    if use_latest:
        result = CloningStrategy.model_validate(result).model_dump()
        result["schema_version"] = __version__

    return result
