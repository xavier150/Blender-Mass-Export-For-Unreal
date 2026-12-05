from dataclasses import dataclass
from pathlib import Path
from typing import Tuple


@dataclass(frozen=True)
class MetaConfig:
    title: str
    config_paths: Tuple[Path, ...]
    max_parallel_exports: int = 1
    max_parallel_checks: int = 1
    max_parallel_audits: int = 1
