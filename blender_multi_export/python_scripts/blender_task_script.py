import contextlib
import io
import json
import os
from pathlib import Path, PurePath

import bpy


def temporary_export_paths(output_folder: PurePath) -> dict[str, PurePath]:
    export_root = output_folder / "ExportedAssets"
    return {
        name: export_root / subfolder
        for name, subfolder in (
            ("bfu_export_static_mesh_file_path", "StaticMesh"),
            ("bfu_export_skeletal_mesh_file_path", "SkeletalMesh"),
            ("bfu_export_skeletal_animation_file_path", "SkeletalAnimation"),
            ("bfu_export_alembic_file_path", "Alembic"),
            ("bfu_export_groom_file_path", "Groom"),
            ("bfu_export_camera_file_path", "Sequencer"),
            ("bfu_export_spline_file_path", "Spline"),
            ("bfu_export_other_file_path", ""),
        )
    }


output_folder = Path(os.environ["BLENDER_EXPORT_OUTPUT_FOLDER"]).resolve()
operation = os.environ.get("BLENDER_EXPORT_OPERATION", "export")
if operation not in ("export", "check_potential_issues", "export_audit"):
    raise ValueError(f"Invalid operation: {operation!r}")
remove_selection_filter = json.loads(os.environ.get("BLENDER_EXPORT_REMOVE_SELECTION_FILTER", "false"))
if not isinstance(remove_selection_filter, bool):
    raise ValueError("BLENDER_EXPORT_REMOVE_SELECTION_FILTER must be a JSON boolean.")
use_temp_folder_for_export = json.loads(os.environ.get("BLENDER_EXPORT_USE_TEMP_FOLDER", "false"))
if not isinstance(use_temp_folder_for_export, bool):
    raise ValueError("BLENDER_EXPORT_USE_TEMP_FOLDER must be a JSON boolean.")

export_type_overrides = json.loads(os.environ.get("BLENDER_EXPORT_TYPE_OVERRIDES", "{}"))
export_type_properties = {
    "static_export_mode": "bfu_use_static_export",
    "static_collection_export_mode": "bfu_use_static_collection_export",
    "skeletal_export_mode": "bfu_use_skeletal_export",
    "animation_export_mode": "bfu_use_animation_export",
    "alembic_export_mode": "bfu_use_alembic_export",
    "groom_simulation_export_mode": "bfu_use_groom_simulation_export",
    "camera_export_mode": "bfu_use_camera_export",
    "spline_export_mode": "bfu_use_spline_export",
}
if not isinstance(export_type_overrides, dict):
    raise ValueError("BLENDER_EXPORT_TYPE_OVERRIDES must be a JSON object.")
for name, value in export_type_overrides.items():
    if name not in export_type_properties or value not in ("as_in_file", "force_true", "force_false"):
        raise ValueError(f"Invalid export type override: {name}={value!r}")

print(f"######### START {operation.upper()} #########")
scene = bpy.context.scene
# Enable complementary outputs so asset/sequence imports have their scripts and metadata.
scene.bfu_use_text_export_log = True
scene.bfu_use_text_import_asset_script = True
scene.bfu_use_text_import_sequence_script = True
scene.bfu_use_text_additional_data = True
for name, value in export_type_overrides.items():
    if value != "as_in_file":
        setattr(scene, export_type_properties[name], value == "force_true")
if use_temp_folder_for_export:
    for name, path in temporary_export_paths(output_folder).items():
        if operation == "export":
            Path(path).mkdir(parents=True, exist_ok=True)
        setattr(scene, name, str(path))
if remove_selection_filter:
    scene.bfu_export_selection_filter = 'default'
if operation == "check_potential_issues":
    print("BME_STAGE=CHECKING", flush=True)
    issues_output = io.StringIO()
    with contextlib.redirect_stdout(issues_output):
        result = bpy.ops.object.checkpotentialissues(show_popup=False)
    print(issues_output.getvalue(), end="", flush=True)
    if result != {'FINISHED'}:
        raise RuntimeError("Potential issues check was cancelled.")
    (output_folder / "check_issues.txt").write_text(issues_output.getvalue(), encoding="utf-8")
else:
    if operation == "export":
        print("BME_STAGE=EXPORTING", flush=True)
        if bpy.ops.object.exportforunreal() != {'FINISHED'}:
            raise RuntimeError("Blender export was cancelled.")
    else:
        print("BME_STAGE=AUDITING", flush=True)

    # Operators print JSON; their return value is only the Blender operator status.
    paths_output = io.StringIO()
    print("BME_STAGE=PATHS", flush=True)
    with contextlib.redirect_stdout(paths_output):
        if operation == "export":
            result = bpy.ops.object.get_export_paths()
        else:
            result = bpy.ops.object.preview_export_paths()
    if result != {'FINISHED'}:
        raise RuntimeError("Could not retrieve the export paths.")
    paths = json.loads(paths_output.getvalue())
    report_name = "export_paths.json" if operation == "export" else "export_preview.json"
    with (output_folder / report_name).open("w", encoding="utf-8") as file:
        json.dump(paths, file)

print("BME_STAGE=VALIDATING", flush=True)
print(f"######### END {operation.upper()} #########")
