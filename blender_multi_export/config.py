import tempfile
from pathlib import Path

blender_executable = "chemin_vers_blender_executable"
export_folder = str(Path(tempfile.gettempdir()) / "BFU_Exports")
logs_folder = Path(__file__).resolve().parent.parent / "logs"
