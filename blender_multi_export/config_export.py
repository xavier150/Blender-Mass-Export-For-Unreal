from dataclasses import dataclass
from pathlib import Path
from typing import Tuple


@dataclass(frozen=True)
class ExportJob:
    title: str
    specific_file_paths: Tuple[Path, ...]
    export_type: str


@dataclass(frozen=True)
class ExportConfig:
    title: str
    jobs: Tuple[ExportJob, ...]
