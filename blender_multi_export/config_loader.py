import json
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Union, cast

from . import config_export, config_meta


def _non_empty_string(value: object, name: str, path: Path) -> str:
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError(f"{path}: {name} must be a non-empty string")
    return value


def _check_keys(data: Dict[str, object], expected: Set[str], path: Path, context: str = "configuration",
                optional: Optional[Set[str]] = None) -> None:
    missing = expected - data.keys()
    unknown = data.keys() - expected - (optional or set())
    if missing:
        raise ValueError(f"{path}: {context} is missing keys: {', '.join(sorted(missing))}")
    if unknown:
        raise ValueError(f"{path}: {context} has unsupported keys: {', '.join(sorted(unknown))}")


def _load_paths(value: object, name: str, path: Path) -> Tuple[Path, ...]:
    if not isinstance(value, list):
        raise ValueError(f"{path}: {name} must be a list")
    resolved_paths: List[Path] = []
    for item in cast(List[object], value):
        item_path = Path(_non_empty_string(item, name, path)).expanduser()
        if not item_path.is_absolute():
            item_path = path.resolve().parent / item_path
        resolved_paths.append(item_path.resolve())
    return tuple(resolved_paths)


def _load_export_type_overrides(data: Dict[str, object], path: Path) -> config_export.ExportTypeOverrides:
    overrides: List[Tuple[str, config_export.ExportOverride]] = []
    for name in config_export.EXPORT_TYPE_MODES:
        if name not in data:
            continue
        value = data[name]
        if not isinstance(value, str) or value not in tuple(config_export.ExportOverride):
            raise ValueError(f"{path}: {name} must be as_in_file, force_true or force_false")
        overrides.append((name, config_export.ExportOverride(value)))
    return tuple(overrides)


def _parse_export_config(data: Dict[str, object], path: Path) -> config_export.ExportConfig:
    _check_keys(data, {"config_title", "export_jobs"}, path,
                optional={"max_parallel_exports", "max_parallel_checks", "max_parallel_audits",
                          "remove_selection_filter", "use_temp_folder_for_export",
                          *config_export.EXPORT_TYPE_MODES})
    title = _non_empty_string(data["config_title"], "config_title", path)
    remove_selection_filter = data.get("remove_selection_filter", False)
    if not isinstance(remove_selection_filter, bool):
        raise ValueError(f"{path}: remove_selection_filter must be a boolean")
    use_temp_folder_for_export = data.get("use_temp_folder_for_export", False)
    if not isinstance(use_temp_folder_for_export, bool):
        raise ValueError(f"{path}: use_temp_folder_for_export must be a boolean")
    settings = config_export.ExportSettings(
        remove_selection_filter, _load_export_type_overrides(data, path), use_temp_folder_for_export)
    jobs = data["export_jobs"]
    if not isinstance(jobs, list):
        raise ValueError(f"{path}: export_jobs must be a list")

    parsed_jobs: List[config_export.ExportJob] = []
    for index, value in enumerate(cast(List[object], jobs), start=1):
        if not isinstance(value, dict):
            raise ValueError(f"{path}: job {index} must be an object")
        job = cast(Dict[str, object], value)
        _check_keys(job, {"job_title"}, path, f"job {index}",
                    optional={"specific_file_paths", "files_in_paths"})
        if "specific_file_paths" not in job and "files_in_paths" not in job:
            raise ValueError(f"{path}: job {index} must contain specific_file_paths or files_in_paths")
        job_title = _non_empty_string(job["job_title"], f"job {index} job_title", path)
        paths = _load_paths(job.get("specific_file_paths", []), f"job {index} specific_file_paths", path)
        folders = _load_paths(job.get("files_in_paths", []), f"job {index} files_in_paths", path)
        parsed_jobs.append(config_export.ExportJob(
            job_title, paths, config_title=title, files_in_paths=folders, settings=settings))
    return config_export.ExportConfig(
        title, tuple(parsed_jobs),
        _load_max_parallel(data, "max_parallel_exports", path),
        _load_max_parallel(data, "max_parallel_checks", path),
        _load_max_parallel(data, "max_parallel_audits", path),
        settings,
    )


def _load_max_parallel(data: Dict[str, object], name: str, path: Path) -> int:
    value = data.get(name, 1)
    if type(value) is not int or value < 1:
        raise ValueError(f"{path}: {name} must be a positive integer")
    return value


def _parse_meta_config(data: Dict[str, object], path: Path) -> config_meta.MetaConfig:
    _check_keys(data, {"config_title", "config_paths"}, path,
                optional={"max_parallel_exports", "max_parallel_checks", "max_parallel_audits"})
    title = _non_empty_string(data["config_title"], "config_title", path)
    paths = _load_paths(data["config_paths"], "config_paths", path)
    if not paths:
        raise ValueError(f"{path}: config_paths must not be empty")
    return config_meta.MetaConfig(
        title, paths,
        _load_max_parallel(data, "max_parallel_exports", path),
        _load_max_parallel(data, "max_parallel_checks", path),
        _load_max_parallel(data, "max_parallel_audits", path),
    )


def load_config(path: Path) -> Union[config_export.ExportConfig, config_meta.MetaConfig]:
    try:
        with path.open(encoding="utf-8") as file:
            data: object = json.load(file)
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON in configuration file '{path}': {error}") from error

    if not isinstance(data, dict):
        raise ValueError(f"{path}: configuration must be a JSON object")
    config_data = cast(Dict[str, object], data)
    if "config_paths" in config_data and "export_jobs" not in config_data:
        return _parse_meta_config(config_data, path)
    if "export_jobs" in config_data and "config_paths" not in config_data:
        return _parse_export_config(config_data, path)
    raise ValueError(f"{path}: configuration must contain either config_paths or export_jobs")
