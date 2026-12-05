from pathlib import Path
from typing import List, Optional, Sequence, Tuple, Union

from . import config_export, config_loader, config_meta
from .console_ui import draw


def _max_parallel_for(
        configuration: Union[config_export.ExportConfig, config_meta.MetaConfig],
        operation: config_export.Operation) -> int:
    return {
        config_export.Operation.EXPORT: configuration.max_parallel_exports,
        config_export.Operation.CHECK_ISSUES: configuration.max_parallel_checks,
        config_export.Operation.AUDIT: configuration.max_parallel_audits,
    }[operation]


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
                 parallel_config: Optional[config_meta.MetaConfig] = None,
                 job: Optional[config_export.ExportJob] = None) -> Optional[config_export.ExportSelection]:
    title = export_config.title if job is None else job.title
    jobs = export_config.jobs if job is None else (job,)
    names = [item.title for item in jobs] if job is None else []
    while True:
        choice, operation, return_index = _show_operation_menu(title, names, back_label, f" ({title})")
        if operation is not None:
            source = export_config if parallel_config is None else parallel_config
            limit = _max_parallel_for(source, operation)
            return config_export.ExportSelection(jobs, limit, operation)
        if choice == return_index:
            return None
        selection = _select_jobs(export_config, parallel_config=parallel_config, job=jobs[choice - 4])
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
                _max_parallel_for(loaded, operation), operation)
        if choice == exit_index:
            return None
        selection = _select_jobs(configs[choice - 4], parallel_config=loaded)
        if selection is not None:
            return selection
