from dataclasses import dataclass
from pathlib import Path
from typing import Tuple


@dataclass(frozen=True)
class ExportJob:
    title: str
    specific_file_paths: Tuple[Path, ...]
    remove_selection_filter: bool = False


@dataclass(frozen=True)
class ExportConfig:
    title: str
    jobs: Tuple[ExportJob, ...]
    max_parallel: int = 1


@dataclass(frozen=True)
class ExportSelection:
    jobs: Tuple[ExportJob, ...]
    max_parallel: int = 1
