from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Tuple


class Operation(str, Enum):
    EXPORT = "export"
    CHECK_ISSUES = "check_potential_issues"
    AUDIT = "export_audit"

    @property
    def label(self) -> str:
        return {
            Operation.EXPORT: "Export",
            Operation.CHECK_ISSUES: "Check Potential Issues",
            Operation.AUDIT: "Get Export Preview Audit",
        }[self]


class ExportOverride(str, Enum):
    AS_IN_FILE = "as_in_file"
    FORCE_TRUE = "force_true"
    FORCE_FALSE = "force_false"


EXPORT_TYPE_MODES = (
    "static_export_mode",
    "static_collection_export_mode",
    "skeletal_export_mode",
    "animation_export_mode",
    "alembic_export_mode",
    "groom_simulation_export_mode",
    "camera_export_mode",
    "spline_export_mode",
)

ExportTypeOverrides = Tuple[Tuple[str, ExportOverride], ...]


@dataclass(frozen=True)
class ExportSettings:
    remove_selection_filter: bool = False
    export_type_overrides: ExportTypeOverrides = ()
    use_temp_folder_for_export: bool = False


@dataclass(frozen=True)
class ExportJob:
    title: str
    specific_file_paths: Tuple[Path, ...] = ()
    config_title: str = ""
    files_in_paths: Tuple[Path, ...] = ()
    settings: ExportSettings = ExportSettings()


@dataclass(frozen=True)
class ExportConfig:
    title: str
    jobs: Tuple[ExportJob, ...]
    max_parallel_exports: int = 1
    max_parallel_checks: int = 1
    max_parallel_audits: int = 1
    settings: ExportSettings = ExportSettings()


@dataclass(frozen=True)
class ExportSelection:
    jobs: Tuple[ExportJob, ...]
    max_parallel: int = 1
    operation: Operation = Operation.EXPORT
