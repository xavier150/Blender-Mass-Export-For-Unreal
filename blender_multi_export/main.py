from . import config_user_Input
from . import export_process
from .console_ui import draw


def main():
    draw.show_intro()
    export_process.prepare_logs_folder()
    start_export()


def start_export():
    try:
        export_config = config_user_Input.get_export_list()
    except (OSError, ValueError) as error:
        raise SystemExit(f"Configuration error: {error}") from error
    if export_config is None:
        return
    if not export_config.jobs:
        draw.message("No export jobs selected.")
        return
    try:
        export_list = export_process.create_export_tasks(list(export_config.jobs), export_config.max_parallel)
    except (OSError, ValueError) as error:
        raise SystemExit(f"Export configuration error: {error}") from error
    if not export_list.tasks:
        return
    export_time_str = export_list.perform_exports()
    total_assets, total_frames = export_list.get_exported_animation_stats()

    draw.show_summary(len(export_list.tasks), total_assets, total_frames, export_time_str,
                      *export_list.get_summary())
    export_list.print_import_commands()