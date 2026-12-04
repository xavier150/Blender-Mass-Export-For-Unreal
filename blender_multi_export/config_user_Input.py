from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from . import config_export, config_loader, config_meta
from .console_ui import draw


def _show_operation_menu(title: str, names: Sequence[str], back_label: str,
                         suffix: str) -> Tuple[int, Optional[config_export.Operation], int]:
    return_index = draw.show_menu(
        title, f"Export All{suffix}", names, back_label,
        action_labels=(f"Check Potential Issues{suffix}", f"Get Export Preview Audit{suffix}"))
    choice = draw.choose_option(return_index)
    operation = {
        1: config_export.Operation.EXPORT,
        2: config_export.Operation.CHECK_ISSUES,
        3: config_export.Operation.AUDIT,
    }.get(choice)
    return choice, operation, return_index


def _select_jobs(export_config: config_export.ExportConfig, back_label: str = "Return", *,
                 max_parallel: Optional[int] = None,
                 job: Optional[config_export.ExportJob] = None) -> Optional[config_export.ExportSelection]:
    limit = export_config.max_parallel if max_parallel is None else max_parallel
    title = export_config.title if job is None else job.title
    jobs = export_config.jobs if job is None else (job,)
    names = [item.title for item in jobs] if job is None else []
    while True:
        choice, operation, return_index = _show_operation_menu(title, names, back_label, f" ({title})")
        if operation is not None:
            return config_export.ExportSelection(jobs, limit, operation)
        if choice == return_index:
            return None
        selection = _select_jobs(export_config, max_parallel=limit, job=jobs[choice - 4])
        if selection is not None:
            return selection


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
        return _select_jobs(loaded, "Exit")

    configs = _load_referenced_configs(loaded)
    while True:
        choice, operation, exit_index = _show_operation_menu(
            loaded.title, [item.title for item in configs], "Exit", "")
        if operation is not None:
            return config_export.ExportSelection(
                tuple(job for export_config in configs for job in export_config.jobs),
                loaded.max_parallel, operation)
        if choice == exit_index:
            return None
        selection = _select_jobs(configs[choice - 4], max_parallel=loaded.max_parallel)
        if selection is not None:
            return selection
