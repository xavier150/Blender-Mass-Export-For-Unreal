from pathlib import Path
from typing import List, Optional, Tuple

from . import bpl, config_export, config_loader, config_meta


def _choose_option(option_count: int) -> int:
    while True:
        choice = input("Choose a number: ")
        try:
            index = int(choice.strip())
        except ValueError:
            print(f"Invalid value: {choice}")
            continue
        if 1 <= index <= option_count:
            bpl.console_utils.clear_console()
            return index
        print(f"Invalid choice: {choice}")


def _select_jobs(export_config: config_export.ExportConfig, back_label: str = "Return") -> Optional[List[config_export.ExportJob]]:
    print(f"\n{export_config.title}")
    print(f"[1] Export All ({export_config.title})")
    print("---------------")
    for index, job in enumerate(export_config.jobs, start=2):
        print(f"[{index}] Export {job.title}")
    return_index = len(export_config.jobs) + 2
    print("---------------")
    print(f"[{return_index}] {back_label}")
    choice = _choose_option(return_index)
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


def get_export_list() -> Optional[List[config_export.ExportJob]]:
    config_path = input("Configuration file path: ").strip().strip('"')
    if not config_path:
        raise ValueError("A configuration file path is required")
    loaded = config_loader.load_config(Path(config_path).expanduser())
    if isinstance(loaded, config_export.ExportConfig):
        return _select_jobs(loaded, "Exit")

    configs = _load_referenced_configs(loaded)
    while True:
        print(f"\n{loaded.title}")
        print("[1] Export All")
        print("---------------")
        for index, export_config in enumerate(configs, start=2):
            print(f"[{index}] {export_config.title}")
        exit_index = len(configs) + 2
        print("---------------")
        print(f"[{exit_index}] Exit")
        choice = _choose_option(exit_index)
        if choice == 1:
            return [job for export_config in configs for job in export_config.jobs]
        if choice == exit_index:
            return None
        selection = _select_jobs(configs[choice - 2])
        if selection is not None:
            return selection
