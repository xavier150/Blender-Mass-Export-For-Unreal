import os
import platform
import time
import subprocess
import shutil
import json
from typing import Dict, List, Optional, Tuple, cast
from . import bpl
from . import config
from . import config_export
from enum import Enum
from pathlib import Path

class TaskExportResult(Enum):
    NOT_STARTED = 1
    SUCCESS = 2
    FAIL = 3
    MISSING_DATA = 4
    SUCCESS_WITH_MULTI_ATTEMPTS = 5


class ExportTask():

    def __init__(self, blend_file: str, remove_selection_filter: bool = False):
        self.blend_file = blend_file
        self.remove_selection_filter = remove_selection_filter

        self.export_sucess: bool = False
        self.export_attempts: int = 0
        self.last_export_folder: Path = Path()
        self.import_asset_data_path: Optional[Path] = None
        self.import_asset_script_path: Optional[Path] = None
        self.export_result: TaskExportResult = TaskExportResult.NOT_STARTED

    def print_task(self, index: int = -1):
        if index == -1:
            string_start = "- "
        else:
            string_start = f"- ({str(index)}) - "

        print(f"{string_start}{self.blend_file}")

    def export_blend_file(self):
        # Clean
        self.export_sucess = False
        self.export_attempts = 0
        self.last_export_folder = Path()
        self.import_asset_data_path = None
        self.import_asset_script_path = None
        self.export_result = TaskExportResult.NOT_STARTED

        blend_file = os.path.basename(self.blend_file)
        print("Start export " + blend_file)
        start_time = time.time()  # Heure de début de l'export

        new_folder: Path = create_unique_folder(config.export_folder, "export_anim")
        self.last_export_folder = new_folder

        script_path = Path(__file__).parent / "python_scripts" / "export_blender_script.py"
        result, attempts = open_blend_file_and_execute_command(
            self.blend_file, script_path, new_folder, self.remove_selection_filter)
        self.export_attempts = attempts
        
        end_time = time.time()  # Heure de fin de l'export
        elapsed_time = end_time - start_time  # Durée écoulée en secondes
        print(f"Export finished in {elapsed_time:.2f}s")

        if result:
            try:
                data_path, import_script_path = load_export_paths(new_folder / "export_paths.json")
            except (OSError, ValueError) as error:
                print(f"Missing export path data for {blend_file}: {error}")
                self.export_result = TaskExportResult.MISSING_DATA
                return
            self.import_asset_data_path = data_path
            self.import_asset_script_path = import_script_path
            self.last_export_folder = data_path.parent
            print("->", blend_file, data_path)

            missing_files = [path for path in (data_path, import_script_path) if not path.is_file()]
            if not missing_files:
                if attempts == 1:
                    self.export_sucess = True
                    self.export_result = TaskExportResult.SUCCESS
                else:
                    self.export_sucess = True
                    self.export_result = TaskExportResult.SUCCESS_WITH_MULTI_ATTEMPTS
            else:
                for path in missing_files:
                    print(f"Missing export file: {path}")
                self.export_sucess = False
                self.export_result = TaskExportResult.MISSING_DATA
        else:
            self.export_sucess = False
            self.export_result = TaskExportResult.FAIL



class ExportTasks():

    def __init__(self):
        self.tasks: List[ExportTask]  = []
        self.debug_export_first_file_only = False

    def add_task(self, blend_file: str, remove_selection_filter: bool = False):
        self.tasks.append(ExportTask(blend_file, remove_selection_filter))

    def print_task_list(self):
        if len(self.tasks) > 0:
            for x, task in enumerate(self.tasks):
                task.print_task(x)
        else:
            print("No tasks found!")
        

    def perform_exports(self):
        clear_export_folder()
        timer = bpl.utils.CounterTimer()
        for task in self.tasks:
            task.export_blend_file()
            if self.debug_export_first_file_only:
                return timer.get_str_time()
        return timer.get_str_time()

    def print_import_commands(self):
        commands = [
            'py "{0}"'.format(task.import_asset_script_path)
            for task in self.tasks
            if task.export_sucess and task.import_asset_script_path is not None
        ]
        if commands:
            print()
            bpl.advprint.print_simple_title("Unreal import commands")
            print()
            print("\n".join(commands))
            print()

    def get_exported_animation_stats(self):
        total_assets = 0
        total_frames = 0

        for x, task in enumerate(self.tasks):
            asset_count = 0
            frames_count = 0

            info_file_path = task.import_asset_data_path
            if task.export_sucess and info_file_path is not None and info_file_path.is_file():
                with info_file_path.open(encoding="utf-8") as json_file:
                    data = json.load(json_file)
                    assets = data.get("assets", [])
                    info = data.get("info", {})

                    asset_count = len(assets)
                    total_assets += asset_count

                    for asset in assets:
                        start_frame = asset.get("animation_start_frame", 0)
                        end_frame = asset.get("animation_end_frame", 0)
                        frames_count += (end_frame - start_frame)
                        total_frames += frames_count
            
            if task.export_result == TaskExportResult.SUCCESS:
                export_result = "SUCCESS"
            elif task.export_result == TaskExportResult.SUCCESS_WITH_MULTI_ATTEMPTS:
                export_result = f"SUCCESS With multiple {str(task.export_attempts)} attempt(s)"
            elif task.export_result == TaskExportResult.MISSING_DATA:
                export_result = "MISSING_DATA"
            elif task.export_result == TaskExportResult.FAIL:
                export_result = "FAIL"
            else: 
                export_result = "Unknow: " + str(task.export_result)

            animation_stat = f"-> {task.blend_file} - {export_result} \n Source: {task.last_export_folder} - {asset_count} assets, {frames_count} frames total"
            
            if task.export_result == TaskExportResult.SUCCESS:
                print(bpl.color_set.green(animation_stat))
            elif task.export_result == TaskExportResult.SUCCESS_WITH_MULTI_ATTEMPTS:
                print(bpl.color_set.yellow(animation_stat))
            elif task.export_result == TaskExportResult.MISSING_DATA:
                print(bpl.color_set.yellow(animation_stat))
            else:
                print(bpl.color_set.red(animation_stat))

        return total_assets, total_frames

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

def create_export_tasks(export_config: List[config_export.ExportJob]) -> ExportTasks:
    export_tasks = ExportTasks()

    for job in export_config:
        if not job.specific_file_paths:
            print(f"Job '{job.title}' has no files configured.")
        for blend_file in job.specific_file_paths:
            if blend_file.suffix.lower() != ".blend":
                raise ValueError(f"Job '{job.title}': not a .blend file: {blend_file}")
            if not blend_file.is_file():
                raise FileNotFoundError(f"Job '{job.title}': file does not exist: {blend_file}")
            export_tasks.add_task(str(blend_file), job.remove_selection_filter)
            print(f"Tâche ajoutée pour : {blend_file}")
    return export_tasks

def clear_export_folder():
    export_folder = config.export_folder
    if os.path.exists(export_folder):
        shutil.rmtree(export_folder)
    os.makedirs(export_folder)

def create_unique_folder(base_folder: str, prefix: str) -> Path:
    folder_exists = True
    folder_number = 1
    folder_path: Path = Path()
    while folder_exists:
        folder_name = f"{prefix}_{folder_number}"
        folder_path = Path(base_folder) / folder_name
        if not folder_path.exists():
            folder_path.mkdir(parents=True)
            folder_exists = False
        else:
            folder_number += 1
    return folder_path

def get_blender_executable() -> str:
    current_system = platform.system()
    if current_system == "Windows":
        return "D:/SteamLibrary/steamapps/common/Blender/blender.exe"
    elif current_system == "Linux":
        return "/media/bleuraven/Game & Data ALT (SSD)/SteamLibrary/steamapps/common/Blender/blender-launcher"
    else:
        return "blender"

def open_blend_file_and_execute_command(blend_file_path: str, script_path: Path, output_folder: Path,
                                       remove_selection_filter: bool = False) -> Tuple[bool, int]:
    blender_executable = get_blender_executable()
 
    # Définir une variable d'environnement pour passer le dossier de sortie
    env = os.environ.copy()
    env['BLENDER_EXPORT_OUTPUT_FOLDER'] = str(output_folder.resolve())
    env['BLENDER_EXPORT_REMOVE_SELECTION_FILTER'] = json.dumps(remove_selection_filter)
    
    # Construire la commande pour ouvrir le fichier Blender et exécuter le script
    blender_command: List[str] = [
        blender_executable,
        "--background",
        blend_file_path,
        "--python",
        str(script_path.resolve())
    ]
    print("Running command:", " ".join(blender_command))
    print("Output folder:", str(output_folder.resolve()))

    max_attempts: int = 10
    attempts: int = 0

    while attempts < max_attempts:
        attempts += 1
        (output_folder / "export_paths.json").unlink(missing_ok=True)
        # Exécuter la commande Blender en tant que processus externe
        print(f"Attempt {attempts}/{max_attempts}...")
        result = subprocess.run(blender_command, capture_output=True, text=True, env=env)

        # Vérifier s'il y a des erreurs Python même si le code de retour est 0
        has_python_error = (
            "SyntaxError:" in result.stderr or 
            "SyntaxError:" in result.stdout or
            "Traceback (most recent call last):" in result.stderr or
            "Traceback (most recent call last):" in result.stdout or
            "Error:" in result.stderr or
            "Exception:" in result.stderr
        )

        if result.returncode == 0 and not has_python_error:
            print("Script executed successfully")
            return True, attempts
        else:
            # Afficher les logs détaillés uniquement en cas d'erreur
            print("=" * 50)
            print(f"Return code: {result.returncode}")
            print("STDOUT:")
            print(result.stdout)
            print("STDERR:")
            print(result.stderr)
            print("=" * 50)
            
            if has_python_error:
                print("Python error detected in Blender output!")
            if result.returncode != 0:
                print(f"Blender failed with return code {result.returncode}")
            print("Script execution failed")
            
    print("All attempts failed.")
    return False, attempts
    

