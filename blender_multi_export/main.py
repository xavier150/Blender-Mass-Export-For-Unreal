from . import config_user_Input
from .config_export import Operation
from . import export_process
from .console_ui import draw


def main():
    draw.show_intro()
    start_export()


def start_export():
    try:
        export_config = config_user_Input.get_export_list()
    except (OSError, ValueError) as error:
        draw.message(f"Error: Configuration error: {error}")
        return
    if export_config is None:
        return
    if not export_config.jobs:
        draw.message("No jobs selected.")
        return
    try:
        export_list = export_process.create_export_tasks(
            list(export_config.jobs), export_config.max_parallel, operation=export_config.operation)
    except (OSError, ValueError) as error:
        draw.message(f"Error: Export configuration error: {error}")
        return
    if not export_list.tasks:
        return
    try:
        export_time_str = export_list.perform_exports()
    except (OSError, ValueError) as error:
        draw.message(f"Error: {export_config.operation.label}: {error}")
        return
    if export_config.operation != Operation.EXPORT:
        draw.show_operation_summary(export_config.operation.label, len(export_list.tasks), export_time_str,
                                    *export_list.get_summary())
        export_list.print_inspection_results()
        return
    total_assets, total_frames = export_list.get_exported_animation_stats()

    draw.show_summary(len(export_list.tasks), total_assets, total_frames, export_time_str,
                      *export_list.get_summary())
    export_list.print_import_commands()