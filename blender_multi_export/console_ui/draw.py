from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Optional, Sequence

from rich.console import Console, Group
from rich.live import Live
from rich.table import Table
from rich.text import Text

from .. import bpl

if TYPE_CHECKING:
    from ..export_process import ExportTask


def show_intro() -> None:
    bpl.console_utils.clear_console()
    bpl.advprint.print_simple_title("Blender Mass Export")


def message(text: str) -> None:
    print(text)


def prompt_config_path() -> str:
    return input("Configuration file path: ").strip().strip('"')


def choose_option(option_count: int) -> int:
    while True:
        choice = input("Choose a number: ")
        try:
            index = int(choice.strip())
        except ValueError:
            message(f"Invalid value: {choice}")
            continue
        if 1 <= index <= option_count:
            bpl.console_utils.clear_console()
            return index
        message(f"Invalid choice: {choice}")


def show_menu(title: str, all_label: str, names: Sequence[str], back_label: str,
              action_labels: Sequence[str] = ()) -> int:
    print(f"\n{title}")
    print(f"[1] {all_label}")
    for index, label in enumerate(action_labels, start=2):
        print(f"[{index}] {label}")
    print("---------------")
    for index, name in enumerate(names, start=len(action_labels) + 2):
        print(f"[{index}] {name}")
    if names:
        print("---------------")
    back_index = len(names) + len(action_labels) + 2
    print(f"[{back_index}] {back_label}")
    return back_index


def show_operation_summary(operation: str, file_count: int, duration: str,
                           succeeded: int, failed: int, errors: int, warnings: int) -> None:
    message(f"\n{operation}: {duration}")
    message(f"Summary: {succeeded} succeeded, {failed} failed, {errors} errors, {warnings} warnings.")
    message(f"Total number of files: {file_count}")


def show_summary(file_count: int, assets: int, frames: int, duration: str,
                 succeeded: int, failed: int, errors: int, warnings: int) -> None:
    print()
    error_label = "error" if errors == 1 else "errors"
    warning_label = "warning" if warnings == 1 else "warnings"
    print(f"Total export time: {duration}")
    print(f"Summary: {succeeded} succeeded, {failed} failed, "
          f"{errors} {error_label}, {warnings} {warning_label}.")
    print()
    print(f"Total number of files: {file_count}")
    print(f"Total assets in all files: {assets}")
    print(f"Total number of frames: {frames}")


def show_import_commands(paths: Sequence[Path]) -> None:
    if paths:
        print()
        bpl.advprint.print_simple_title("Unreal import commands")
        print()
        print("\n".join(f'py "{path}"' for path in paths))
        print()


def show_task(task: ExportTask, index: int = -1) -> None:
    prefix = "- " if index == -1 else f"- ({index}) - "
    print(f"{prefix}{task.blend_file}")


class LiveProgress:
    def __init__(self, tasks: Sequence[ExportTask], console: Optional[Console] = None) -> None:
        self.tasks = tasks
        self.console = console if console is not None else Console()
        self.live = Live(console=self.console, auto_refresh=False, redirect_stdout=False,
                         redirect_stderr=False, vertical_overflow="visible")

    def __enter__(self) -> LiveProgress:
        self.live.start()
        self.refresh()
        return self

    def __exit__(self, _exc_type: object, _exc: object, _traceback: object) -> None:
        self.live.stop()

    def refresh(self) -> None:
        count = len(self.tasks)
        states = [task.progress for task in self.tasks]
        stages = [
            f"{state.stage} ({bpl.utils.get_formatted_time(state.elapsed, compact=True)})"
            if state.elapsed is not None else state.stage
            for state in states
        ]
        percent = sum(state.percent for state in states) / count if count else 0
        header = Text(f"Overall: {percent:5.1f}%  Files: {count}", no_wrap=True, overflow="ellipsis")
        bar_width = min(20, max(5, self.console.size.width - 65))
        table = Table(expand=True)
        table.add_column("Job", ratio=2, no_wrap=True, overflow="ellipsis")
        table.add_column("Status", width=7, no_wrap=True)
        table.add_column("Progress", width=bar_width + 7, no_wrap=True)
        table.add_column("Stage", width=max([16] + [len(stage) for stage in stages]),
                         no_wrap=True, overflow="ellipsis")
        table.add_column("File", ratio=1, no_wrap=True, overflow="ellipsis")
        styles = {"Pending": "dim", "Running": "cyan", "OK": "green", "Failed": "red"}
        for task, state, stage in zip(self.tasks, states, stages):
            filled = state.percent * bar_width // 100
            bar = f"[{('#' * filled).ljust(bar_width, '-')}] {state.percent:>3}%"
            job_label = task.job_title or Path(task.blend_file).stem
            if task.config_title:
                job_label = f"[{task.config_title}] {job_label}"
            table.add_row(Text(job_label),
                          Text(state.status.value, style=styles[state.status.value]),
                          Text(bar), Text(stage), Text(Path(task.blend_file).name))
        self.live.update(Group(header, table), refresh=True)
