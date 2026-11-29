import contextlib
import io
import json
import os
from pathlib import Path

import bpy

output_folder = Path(os.environ["BLENDER_EXPORT_OUTPUT_FOLDER"])
remove_selection_filter = json.loads(os.environ.get("BLENDER_EXPORT_REMOVE_SELECTION_FILTER", "false"))
if not isinstance(remove_selection_filter, bool):
    raise ValueError("BLENDER_EXPORT_REMOVE_SELECTION_FILTER must be a JSON boolean.")

print('######### START EXPORT #########')
if remove_selection_filter:
    bpy.context.scene.bfu_export_selection_filter = 'default'
print("BME_STAGE=EXPORTING", flush=True)
if bpy.ops.object.exportforunreal() != {'FINISHED'}:
    raise RuntimeError("Blender export was cancelled.")

# The operator prints JSON; its return value is only the Blender operator status.
paths_output = io.StringIO()
print("BME_STAGE=PATHS", flush=True)
with contextlib.redirect_stdout(paths_output):
    if bpy.ops.object.get_export_paths() != {'FINISHED'}:
        raise RuntimeError("Could not retrieve the export paths.")
paths = json.loads(paths_output.getvalue())
with (output_folder / "export_paths.json").open("w", encoding="utf-8") as file:
    json.dump(paths, file)

print("BME_STAGE=VALIDATING", flush=True)
print('######### END EXPORT #########')
