from pathlib import Path
from typing import List, Optional, Tuple

from . import config_export, config_loader, config_meta
from .console_ui import draw


def _select_jobs(export_config: config_export.ExportConfig, back_label: str = "Return") -> Optional[List[config_export.ExportJob]]:
    return_index = draw.show_menu(export_config.title, f"Export All ({export_config.title})",
                                 [f"Export {job.title}" for job in export_config.jobs], back_label)
    choice = draw.choose_option(return_index)
    if choice == 1:
        return list(export_config.jobs)
    if choice == return_index:
        return None
    return [export_config.jobs[choice - 2]]


def _load_referenced_configs(meta: config_meta.MetaConfig) -> Tuple[config_export.ExportConfig, ...]:
    configs: List[config_export.ExportConfig] = []
    for path in meta.config_paths:
        loaded = config_loader.load_config(path)
        if not isinstance(loaded, config_export.ExportConfig):
            raise ValueError(f"{path}: a meta configuration may only reference export configurations")
        configs.append(loaded)
    return tuple(configs)


def get_export_list() -> Optional[config_export.ExportSelection]:
    config_path = draw.prompt_config_path()
    if not config_path:
        raise ValueError("A configuration file path is required")
    loaded = config_loader.load_config(Path(config_path).expanduser())
    if isinstance(loaded, config_export.ExportConfig):
        jobs = _select_jobs(loaded, "Exit")
        return None if jobs is None else config_export.ExportSelection(tuple(jobs), loaded.max_parallel)

    configs = _load_referenced_configs(loaded)
    while True:
        exit_index = draw.show_menu(loaded.title, "Export All", [item.title for item in configs], "Exit")
        choice = draw.choose_option(exit_index)
        if choice == 1:
            return config_export.ExportSelection(
                tuple(job for export_config in configs for job in export_config.jobs), loaded.max_parallel)
        if choice == exit_index:
            return None
        selection = _select_jobs(configs[choice - 2])
        if selection is not None:
            return config_export.ExportSelection(tuple(selection), loaded.max_parallel)
