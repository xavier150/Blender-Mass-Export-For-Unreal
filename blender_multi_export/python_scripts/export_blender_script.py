import contextlib
import io
import json
import os
from pathlib import Path

import bpy

output_folder = Path(os.environ["BLENDER_EXPORT_OUTPUT_FOLDER"])

print('######### START EXPORT #########')
if bpy.ops.object.exportforunreal() != {'FINISHED'}:
    raise RuntimeError("Blender export was cancelled.")

# The operator prints JSON; its return value is only the Blender operator status.
paths_output = io.StringIO()
with contextlib.redirect_stdout(paths_output):
    if bpy.ops.object.get_export_paths() != {'FINISHED'}:
        raise RuntimeError("Could not retrieve the export paths.")
paths = json.loads(paths_output.getvalue())
with (output_folder / "export_paths.json").open("w", encoding="utf-8") as file:
    json.dump(paths, file)

print('######### END EXPORT #########')
