from dataclasses import dataclass
from pathlib import Path
from typing import Tuple


@dataclass(frozen=True)
class MetaConfig:
    title: str
    config_paths: Tuple[Path, ...]
    max_parallel: int = 1
