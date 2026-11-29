from . import bpl
from . import config_user_Input
from . import export_process



def main():
    bpl.console_utils.clear_console()
    bpl.advprint.print_simple_title("Blender Mass Export")
    start_export()

def start_export():

    # export_folders = ["M:/MMVS_ProjectFiles/Other/BlenderMultiExport/test_file"]
    try:
        export_config = config_user_Input.get_export_list()
    except (OSError, ValueError) as error:
        raise SystemExit(f"Configuration error: {error}") from error
    if export_config is None:
        return
    if not export_config:
        print("No export jobs selected.")
        return
    print("----")
    try:
        export_list = export_process.create_export_tasks(export_config)
    except (OSError, ValueError) as error:
        raise SystemExit(f"Export configuration error: {error}") from error
    export_list.print_task_list()
    if not export_list.tasks:
        return
    print("----")
    #export_list.debug_export_first_file_only = True
    export_time_str = export_list.perform_exports()
    total_assets, total_frames = export_list.get_exported_animation_stats()

    print()
    print(f"Total number of files: {str(len(export_list.tasks))}")
    print(f"Total assets in all files: {total_assets}")
    print(f"Total number of frames: {total_frames}")
    print(f"Total export time: " + export_time_str)
    export_list.print_import_commands()