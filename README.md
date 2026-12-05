# Blender Mass Export For Unreal

Batch-export Blender files to Unreal Engine with the [Blender-For-UnrealEngine addon](https://github.com/xavier150/Blender-For-UnrealEngine-Addons).

Requires Blender For Unreal Engine 4.4.9 or later.

## Usage

```shell
python -m pip install -r requirements.txt
python run_blender_multi_export.py
```

Enter a JSON configuration path, select all files or a specific job, and choose an action:

- **Export All**: export the selected files.
- **Check Potential Issues**: display potential warnings and errors.
- **Get Export Preview Audit**: save a report of planned exports and Unreal imports without exporting. Its location is shown in the console.

After exporting, copy the final `py "..."` commands into the Unreal Editor console.
Results and logs are saved in a numbered folder under `Temp/BFU_Exports`.

## Configuration

Paths can be absolute or relative to the JSON file's directory. Replace example paths with existing files.

A meta configuration groups export configurations:

```json
{
  "config_title": "Blender Multi Export",
  "max_parallel_exports": 1,
  "max_parallel_checks": 1,
  "max_parallel_audits": 1,
  "config_paths": ["rigs.json", "animations.json", "static.json", "others.json"]
}
```

An export configuration lists `.blend` files by job:

```json
{
  "config_title": "Rigs",
  "max_parallel_exports": 1,
  "max_parallel_checks": 1,
  "max_parallel_audits": 1,
  "remove_selection_filter": false,
  "use_temp_folder_for_export": false,
  "skeletal_export_mode": "force_true",
  "export_jobs": [
    {
      "job_title": "Cobble Rigs",
      "specific_file_paths": ["Assets/Cobble.blend"]
    }
  ]
}
```

| Configuration option | Values | Description |
|---|---|---|
| `max_parallel_exports` | Positive integer; default `1` | Maximum simultaneous Blender processes for exports. A meta configuration overrides its children. |
| `max_parallel_checks` | Positive integer; default `1` | Maximum simultaneous Blender processes for potential-issues checks. A meta configuration overrides its children. |
| `max_parallel_audits` | Positive integer; default `1` | Maximum simultaneous Blender processes for export audits. A meta configuration overrides its children. |
| `remove_selection_filter` | `true` / `false`; default `false` | Remove the scene's export selection restriction. |
| `use_temp_folder_for_export` | `true` / `false`; default `false` | Export under a unique temporary `ExportedAssets` folder, retained for Unreal imports. |

Replace the former `max_parallel` option with these three options; the old name is no longer accepted.

Export settings apply to all jobs in their export configuration, including when launched through a meta configuration.

Job options:

| Parameter | Values | Description |
|---|---|---|
| `job_title` | String (required) | Job name displayed in the menu. |
| `specific_file_paths` | Array of `.blend` paths | Explicit files to export. |
| `files_in_paths` | Array of directory paths | Find `.blend` files recursively, including subfolders. |
Provide `specific_file_paths`, `files_in_paths`, or both. Example: `"files_in_paths": ["Assets/Animations"]`. Directory searches do not add files already listed or discovered.

Export modes belong at the configuration root and are independent: `as_in_file` (default) preserves the scene setting, `force_true` enables it, and `force_false` disables it.

| Parameter | Export type |
|---|---|
| `static_export_mode` | Static meshes |
| `static_collection_export_mode` | Static mesh collections |
| `skeletal_export_mode` | Skeletal meshes |
| `animation_export_mode` | Animations |
| `alembic_export_mode` | Alembic |
| `groom_simulation_export_mode` | Groom simulations |
| `camera_export_mode` | Cameras |
| `spline_export_mode` | Splines |

Without temporary exports, use distinct output paths for concurrent exports.

<sub>TODO: Remove the unused legacy Blender scripts.</sub>
<br><sub>TODO: Add configurable preparation scripts before Blender exports / Unreal imports.</sub>

## Support

[Discord - BleuRaven side projects](https://discord.gg/XuYeGCFtxa)
