import concurrent.futures
import json
import os
import platform
import re
import subprocess
import threading
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple, cast

from . import bpl, config, config_export
from .console_ui import draw


LOG_HEADER = "Blender Mass Export log\n"
LOG_MESSAGE_PATTERN = re.compile(
    r"(?:^(?:\[Rig Updater\]\s+)?|\|\s+)(Warning|Error)(?:[:;]\s*|\s+)(.*)",
    re.IGNORECASE,
)
ANSI_PATTERN = re.compile(r"\x1b\[[0-9;]*m")


def log_message_severity(line: str) -> Optional[str]:
    clean_line = ANSI_PATTERN.sub("", line).strip()
    message = LOG_MESSAGE_PATTERN.search(clean_line)
    if message:
        return message.group(1).lower()
    if line.strip().startswith(f"- {bpl.color_set.Colors.YELLOW}"):
        return "warning"
    return None


class TaskExportResult(Enum):
    NOT_STARTED = 1
    SUCCESS = 2
    FAIL = 3
    MISSING_DATA = 4
    SUCCESS_WITH_MULTI_ATTEMPTS = 5


class TaskStatus(str, Enum):
    PENDING = "Pending"
    RUNNING = "Running"
    OK = "OK"
    FAILED = "Failed"


@dataclass(frozen=True)
class TaskProgress:
    status: TaskStatus = TaskStatus.PENDING
    completed: int = 0
    stage: str = "Waiting"
    elapsed: Optional[float] = None

    @property
    def percent(self) -> int:
        # Progress counts four completed stages, not elapsed export time.
        return self.completed * 25


class ExportTask:
    def __init__(self, blend_file: str, remove_selection_filter: bool = False, job_title: str = "",
                 export_type_overrides: config_export.ExportTypeOverrides = (),
                 use_temp_folder_for_export: bool = False, config_title: str = "",
                 operation: config_export.Operation = config_export.Operation.EXPORT):
        self.blend_file = blend_file
        self.remove_selection_filter = remove_selection_filter
        self.job_title = job_title
        self.config_title = config_title
        self.export_type_overrides = export_type_overrides
        self.use_temp_folder_for_export = use_temp_folder_for_export
        self.operation = operation
        self.check_output = ""
        self.preview_export_paths: List[str] = []
        self.preview_import_paths: List[str] = []
        self.export_sucess = False
        self.export_attempts = 0
        self.last_export_folder = Path()
        self.import_asset_data_path: Optional[Path] = None
        self.import_asset_script_path: Optional[Path] = None
        self.export_result = TaskExportResult.NOT_STARTED
        self.progress = TaskProgress()
        self.error = ""
        self.log_errors = 0
        self.log_warnings = 0
        self.log_path: Optional[Path] = None
        self.workspace_folder: Optional[Path] = None
        self.export_folder: Optional[Path] = None

    def print_task(self, index: int = -1) -> None:
        draw.show_task(self, index)

    def export_blend_file(self, on_progress: Optional[Callable[[], None]] = None) -> None:
        self.export_sucess = False
        self.export_attempts = 0
        self.import_asset_data_path = None
        self.import_asset_script_path = None
        self.export_result = TaskExportResult.NOT_STARTED
        self.error = ""
        self.log_errors = 0
        self.log_warnings = 0
        self.log_path = None
        self.workspace_folder = None
        self.check_output = ""
        self.preview_export_paths = []
        self.preview_import_paths = []
        timer = bpl.utils.CounterTimer()

        def notify(completed: int, stage: str) -> None:
            self.progress = TaskProgress(TaskStatus.RUNNING, completed, stage)
            if on_progress is not None:
                on_progress()

        def count_log_message(line: str) -> None:
            severity = log_message_severity(line)
            if severity == "error":
                self.log_errors += 1
            elif severity == "warning":
                self.log_warnings += 1

        notify(0, "Opening")
        try:
            base_folder = self.export_folder if self.export_folder is not None else Path(config.export_folder)
            folder = create_unique_folder(str(base_folder), Path(self.blend_file).stem)
            self.workspace_folder = folder
            self.last_export_folder = folder
            self.log_path = create_log_file(folder)
            script = Path(__file__).parent / "python_scripts" / "blender_task_script.py"
            success, self.export_attempts = open_blend_file_and_execute_command(
                self.blend_file, script, folder, self.remove_selection_filter, notify,
                export_type_overrides=self.export_type_overrides,
                use_temp_folder_for_export=self.use_temp_folder_for_export, log_path=self.log_path,
                log_message=count_log_message, operation=self.operation)
            if not success:
                self.error = f"Blender failed after {self.export_attempts} attempt(s)."
                self.export_result = TaskExportResult.FAIL
            else:
                notify(3, "Validating results")
                try:
                    if self.operation == config_export.Operation.CHECK_ISSUES:
                        self.check_output = (folder / "check_issues.txt").read_text(encoding="utf-8")
                    elif self.operation == config_export.Operation.AUDIT:
                        self.preview_export_paths, self.preview_import_paths = load_preview_paths(
                            folder / "export_preview.json")
                    else:
                        data_path, script_path = load_export_paths(folder / "export_paths.json")
                        self.import_asset_data_path = data_path
                        self.import_asset_script_path = script_path
                        self.last_export_folder = data_path.parent
                        missing = [path for path in (data_path, script_path) if not path.is_file()]
                        if missing:
                            raise FileNotFoundError("Missing export file(s): " + ", ".join(map(str, missing)))
                except (OSError, ValueError) as error:
                    self.error = (
                        f"Missing export path data: {error}" if self.operation == config_export.Operation.EXPORT
                        else f"Invalid {self.operation.label} result: {error}")
                    self.export_result = TaskExportResult.MISSING_DATA
                else:
                    self.export_sucess = True
                    self.export_result = (TaskExportResult.SUCCESS if self.export_attempts == 1
                                          else TaskExportResult.SUCCESS_WITH_MULTI_ATTEMPTS)
        except (OSError, ValueError) as error:
            self.error = str(error)
            self.export_result = TaskExportResult.FAIL

        self.progress = TaskProgress(
            TaskStatus.OK if self.export_sucess else TaskStatus.FAILED,
            4 if self.export_sucess else self.progress.completed,
            "Completed" if self.export_sucess else self.export_result.name,
            timer.get_time())
        if on_progress is not None:
            on_progress()


class ExportTasks:
    def __init__(self, max_parallel: int = 1,
                 operation: config_export.Operation = config_export.Operation.EXPORT):
        if type(max_parallel) is not int or max_parallel < 1:
            raise ValueError("max_parallel must be a positive integer")
        self.tasks: List[ExportTask] = []
        self.max_parallel = max_parallel
        self.operation = operation
        self.audit_report_path: Optional[Path] = None
        self.debug_export_first_file_only = False

    def add_task(self, blend_file: str, remove_selection_filter: bool = False, job_title: str = "",
                 export_type_overrides: config_export.ExportTypeOverrides = (),
                 use_temp_folder_for_export: bool = False, config_title: str = "") -> None:
        self.tasks.append(ExportTask(
            blend_file, remove_selection_filter, job_title, export_type_overrides,
            use_temp_folder_for_export=use_temp_folder_for_export, config_title=config_title,
            operation=self.operation))

    def print_task_list(self) -> None:
        if not self.tasks:
            draw.message("No tasks found!")
        for index, task in enumerate(self.tasks):
            task.print_task(index)

    def perform_exports(self) -> str:
        if not self.tasks:
            return "0 seconds"
        job_folder = prepare_export_folder()
        draw.message(f"{self.operation.label} and log folder: {job_folder}")
        timer = bpl.utils.CounterTimer()
        tasks = self.tasks[:1] if self.debug_export_first_file_only else self.tasks
        for task in tasks:
            task.export_folder = job_folder
        lock = threading.Lock()
        with draw.LiveProgress(tasks) as display:
            def refresh() -> None:
                with lock:
                    display.refresh()

            run_export_tasks(tasks, self.max_parallel, refresh)
        for task in tasks:
            if task.error:
                draw.message(f"ERROR: {task.job_title}: {task.blend_file}: {task.error}")
        if self.operation == config_export.Operation.AUDIT:
            self.audit_report_path = job_folder / "export_audit.json"
            save_audit_report(self.audit_report_path, tasks)
        return timer.get_str_time()

    def print_inspection_results(self) -> None:
        if self.operation == config_export.Operation.CHECK_ISSUES:
            for task in self.tasks:
                if task.check_output:
                    draw.message(f"\n[{task.config_title}] {task.job_title}: {task.blend_file}")
                    draw.message(task.check_output)
        elif self.operation == config_export.Operation.AUDIT and self.audit_report_path is not None:
            exports = {path for task in self.tasks for path in task.preview_export_paths}
            imports = {path for task in self.tasks for path in task.preview_import_paths}
            draw.message(f"Audit: {len(exports)} export file(s), {len(imports)} Unreal import path(s).")
            draw.message(f"Audit report: {self.audit_report_path}")
            if any(not task.export_sucess for task in self.tasks):
                draw.message("Warning: audit is incomplete; see failed files in the report.")

    def print_import_commands(self) -> None:
        draw.show_import_commands([
            task.import_asset_script_path for task in self.tasks
            if task.export_sucess and task.import_asset_script_path is not None
        ])

    def get_summary(self) -> Tuple[int, int, int, int]:
        completed = [task for task in self.tasks
                     if task.progress.status in (TaskStatus.OK, TaskStatus.FAILED)]
        succeeded = sum(task.progress.status == TaskStatus.OK for task in completed)
        failed = len(completed) - succeeded
        errors = sum(task.log_errors + bool(task.error) for task in completed)
        warnings = sum(task.log_warnings for task in completed)
        return succeeded, failed, errors, warnings

    def get_exported_animation_stats(self) -> Tuple[int, int]:
        total_assets = 0
        total_frames = 0
        for task in self.tasks:
            path = task.import_asset_data_path
            if not task.export_sucess or path is None:
                continue
            with path.open(encoding="utf-8") as file:
                data = json.load(file)
            assets = data.get("assets", [])
            total_assets += len(assets)
            for asset in assets:
                total_frames += asset.get("animation_end_frame", 0) - asset.get("animation_start_frame", 0)
        return total_assets, total_frames


def run_export_tasks(tasks: Sequence[ExportTask], max_parallel: int,
                     on_progress: Optional[Callable[[], None]] = None) -> None:
    if type(max_parallel) is not int or max_parallel < 1:
        raise ValueError("max_parallel must be a positive integer")
    waiting = list(range(len(tasks)))
    running: Dict[concurrent.futures.Future[None], int] = {}
    keys = [os.path.normcase(os.path.realpath(task.blend_file)) for task in tasks]
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_parallel) as pool:
        while waiting or running:
            for index in waiting[:]:
                if len(running) >= max_parallel:
                    break
                # Preserve duplicate-file order while allowing independent files to run.
                if any(keys[index] == keys[other] for other in running.values()):
                    continue
                if any(keys[index] == keys[other] for other in waiting if other < index):
                    continue
                running[pool.submit(tasks[index].export_blend_file, on_progress)] = index
                waiting.remove(index)
            finished, _ = concurrent.futures.wait(running, return_when=concurrent.futures.FIRST_COMPLETED)
            for future in finished:
                running.pop(future)
                future.result()


def load_export_paths(path: Path) -> Tuple[Path, Path]:
    with path.open(encoding="utf-8") as file:
        data: object = json.load(file)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: export paths must be a JSON object")
    paths_data = cast(Dict[str, object], data)
    paths: List[Path] = []
    for key in ("import_asset_data_path", "import_asset_script_path"):
        value = paths_data.get(key)
        if not isinstance(value, str) or not value.strip() or "\0" in value:
            raise ValueError(f"{path}: {key} must be a non-empty path")
        file_path = Path(value)
        if not file_path.is_absolute():
            raise ValueError(f"{path}: {key} must be an absolute path")
        paths.append(file_path)
    return paths[0], paths[1]


def load_preview_paths(path: Path) -> Tuple[List[str], List[str]]:
    with path.open(encoding="utf-8") as file:
        data: object = json.load(file)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: preview paths must be a JSON object")
    preview = cast(Dict[str, object], data)
    result: List[List[str]] = []
    for key in ("export_paths", "import_paths"):
        values = preview.get(key)
        if not isinstance(values, list):
            raise ValueError(f"{path}: {key} must be a list of paths")
        paths: List[str] = []
        for value in cast(List[object], values):
            if not isinstance(value, str) or not value.strip() or "\0" in value:
                raise ValueError(f"{path}: {key} must contain non-empty paths")
            paths.append(value)
        result.append(paths)
    return result[0], result[1]


def save_audit_report(path: Path, tasks: Sequence[ExportTask]) -> None:
    # The API returns independent lists, not one export/import pair per asset.
    report: Dict[str, object] = {
        "complete": all(task.export_sucess for task in tasks),
        "export_paths": list(dict.fromkeys(path for task in tasks for path in task.preview_export_paths)),
        "import_paths": list(dict.fromkeys(path for task in tasks for path in task.preview_import_paths)),
        "files": [
            {
                "blend_file": task.blend_file,
                "config_title": task.config_title,
                "job_title": task.job_title,
                "status": task.progress.status.value,
                "error": task.error,
                "export_paths": task.preview_export_paths,
                "import_paths": task.preview_import_paths,
            }
            for task in tasks
        ],
    }
    with path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)


def _collect_job_file_paths(job: config_export.ExportJob) -> List[Path]:
    # Preserve explicit entries; deduplicate only files discovered through folders.
    paths = list(job.specific_file_paths)
    seen = {os.path.normcase(os.path.realpath(path)) for path in paths}

    def raise_scan_error(error: OSError) -> None:
        raise error

    for folder in job.files_in_paths:
        if not folder.exists():
            raise FileNotFoundError(f"Job '{job.title}': directory does not exist: {folder}")
        if not folder.is_dir():
            raise NotADirectoryError(f"Job '{job.title}': not a directory: {folder}")
        discovered: List[Path] = []
        # The error callback prevents unreadable subfolders from being silently skipped.
        for directory, _, filenames in os.walk(folder, onerror=raise_scan_error):
            for filename in filenames:
                path = Path(directory) / filename
                if path.suffix.lower() == ".blend":
                    discovered.append(path.resolve())
        for path in sorted(discovered, key=lambda item: item.as_posix()):
            key = os.path.normcase(os.path.realpath(path))
            if key not in seen:
                seen.add(key)
                paths.append(path)
    return paths


def create_export_tasks(export_config: List[config_export.ExportJob], max_parallel: int = 1, *,
                        operation: config_export.Operation = config_export.Operation.EXPORT) -> ExportTasks:
    tasks = ExportTasks(max_parallel, operation)
    for job in export_config:
        paths = _collect_job_file_paths(job)
        if not paths:
            draw.message(f"Job '{job.title}': no .blend files to export.")
        for path in paths:
            if path.suffix.lower() != ".blend":
                raise ValueError(f"Job '{job.title}': not a .blend file: {path}")
            if not path.is_file():
                raise FileNotFoundError(f"Job '{job.title}': file does not exist: {path}")
            tasks.add_task(str(path), job.settings.remove_selection_filter, job.title,
                           job.settings.export_type_overrides,
                           use_temp_folder_for_export=job.settings.use_temp_folder_for_export,
                           config_title=job.config_title)
    return tasks


def prepare_export_folder() -> Path:
    base_folder = Path(config.export_folder)
    base_folder.mkdir(parents=True, exist_ok=True)
    index = 1
    while True:
        folder = base_folder / f"Job{index}"
        try:
            folder.mkdir()
        except FileExistsError:
            index += 1
        else:
            return folder


def create_log_file(folder: Path) -> Path:
    index = 1
    while True:
        suffix = "" if index == 1 else f"_{index}"
        path = folder / f"export{suffix}.log"
        try:
            with path.open("x", encoding="utf-8") as file:
                file.write(LOG_HEADER)
        except FileExistsError:
            index += 1
        else:
            return path


def create_unique_folder(base_folder: str, prefix: str) -> Path:
    base = Path(base_folder)
    base.mkdir(parents=True, exist_ok=True)
    index = 1
    while True:
        suffix = "" if index == 1 else str(index)
        folder = base / f"{prefix}{suffix}"
        try:
            folder.mkdir()
        except FileExistsError:
            index += 1
        else:
            return folder


def get_blender_executable() -> str:
    if platform.system() == "Windows":
        return "D:/SteamLibrary/steamapps/common/Blender/blender.exe"
    if platform.system() == "Linux":
        return "/media/bleuraven/Game & Data ALT (SSD)/SteamLibrary/steamapps/common/Blender/blender-launcher"
    return "blender"


def open_blend_file_and_execute_command(blend_file_path: str, script_path: Path, output_folder: Path,
                                       remove_selection_filter: bool = False,
                                       progress: Optional[Callable[[int, str], None]] = None,
                                       export_type_overrides: config_export.ExportTypeOverrides = (),
                                       use_temp_folder_for_export: bool = False,
                                       log_path: Optional[Path] = None,
                                       log_message: Optional[Callable[[str], None]] = None,
                                       operation: config_export.Operation = config_export.Operation.EXPORT) -> Tuple[bool, int]:
    if log_path is None:
        log_path = create_log_file(output_folder)
    env = os.environ.copy()
    env["BLENDER_EXPORT_OUTPUT_FOLDER"] = str(output_folder.resolve())
    env["BLENDER_EXPORT_REMOVE_SELECTION_FILTER"] = json.dumps(remove_selection_filter)
    env["BLENDER_EXPORT_TYPE_OVERRIDES"] = json.dumps(dict(export_type_overrides))
    env["BLENDER_EXPORT_USE_TEMP_FOLDER"] = json.dumps(use_temp_folder_for_export)
    env["BLENDER_EXPORT_OPERATION"] = operation.value
    command = [get_blender_executable(), "--background", blend_file_path,
               "--python-exit-code", "1", "--python", str(script_path.resolve())]
    stages = {"BME_STAGE=EXPORTING": (1, "Exporting"),
              "BME_STAGE=CHECKING": (1, "Checking issues"),
              "BME_STAGE=AUDITING": (1, "Previewing paths"),
              "BME_STAGE=PATHS": (2, "Collecting paths"),
              "BME_STAGE=VALIDATING": (3, "Validating files")}
    fatal_markers = ("SyntaxError:", "Traceback (most recent call last):", "Exception:")
    if operation == config_export.Operation.EXPORT:
        fatal_markers += ("Error:",)
    max_attempts = 10 if operation == config_export.Operation.EXPORT else 1
    for attempt in range(1, max_attempts + 1):
        if progress is not None:
            progress(0, f"Opening ({attempt}/{max_attempts})")
        for report_name in ("export_paths.json", "export_preview.json", "check_issues.txt"):
            (output_folder / report_name).unlink(missing_ok=True)
        has_error = False
        with log_path.open("a", encoding="utf-8") as log:
            log.write(f"\nAttempt {attempt}/{max_attempts}\nCommand: {command!r}\n")
            with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, encoding="utf-8", errors="replace", bufsize=1, env=env) as process:
                assert process.stdout is not None
                try:
                    for line in process.stdout:
                        log.write(line)
                        if log_message is not None:
                            log_message(line)
                        marker = line.rstrip("\r\n")
                        if marker in stages and progress is not None:
                            progress(*stages[marker])
                        if any(error in line for error in fatal_markers):
                            has_error = True
                    returncode = process.wait()
                    log.write(f"\nReturn code: {returncode}\n")
                finally:
                    if process.poll() is None:
                        process.terminate()
                        process.wait()
        if returncode == 0 and not has_error:
            return True, attempt
    return False, max_attempts
