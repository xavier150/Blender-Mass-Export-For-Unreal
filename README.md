# Blender Mass Export For Unreal

A script to batch-export assets from multiple Blender files to Unreal Engine using the [Blender-For-UnrealEngine addon](https://github.com/xavier150/Blender-For-UnrealEngine-Addons).

![Export results in the VS Code terminal](https://github.com/xavier150/Blender-Mass-Export-For-Unreal/wiki/images/terminal_result.png)

Requires Blender For Unreal Engine 4.4.9 or later.

## Usage

Install the console dependency once: `python -m pip install -r requirements.txt`.

Run `python run_blender_multi_export.py` and enter the path of a JSON configuration file. Select a job or export all jobs.

Exports use the settings and output paths saved in each Blender scene. After exporting, copy the `py "..."` commands displayed at the bottom into the Unreal Editor console.
Export logs, asset/sequence import scripts and additional data are always enabled for importing.

## Configuration

A configuration can be either a meta configuration or an export configuration. File paths can be absolute or relative to the JSON file's directory.

A meta configuration groups independent export configurations:

```json
{
  "config_title": "Blender Multi Export",
  "max_parallel": 1,
  "config_paths": ["rigs.json", "animations.json", "static.json", "others.json"]
}
```

An export configuration contains jobs. Each job specifies the exact `.blend` files to export:

```json
{
  "config_title": "Rigs",
  "max_parallel": 1,
  "export_jobs": [
    {
      "job_title": "Cobble Rigs",
      "remove_selection_filter": false,
      "skeletal_export_mode": "force_true",
      "specific_file_paths": ["Assets/Cobble.blend"]
    }
  ]
}
```

| Configuration option | Values | Description |
|---|---|---|
| `max_parallel` | Positive integer (optional; default `1`) | Maximum simultaneous Blender processes. The file selected at startup sets the limit, including when using a meta configuration. |

Job options:

| Parameter | Values | Description |
|---|---|---|
| `job_title` | String (required) | Job name displayed in the menu. |
| `specific_file_paths` | Array of `.blend` paths (required) | Exact files to export; absolute or relative to the configuration file. |
| `remove_selection_filter` | `true` / `false` (optional; default `false`) | Remove the scene's export selection restriction. When `false`, preserve its saved filter. |

Export type options are independent and optional: `as_in_file` (default, including when omitted) preserves the scene setting, `force_true` enables it, and `force_false` disables it. Enabling one type does not disable the others.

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

Replace the example path with an existing `.blend` file. Empty job and file lists are allowed; a selection with no files does not start an export.

The live table shows Job, Status, Progress, Stage and File for each Blender file, in configuration order. Progress measures completed stages (opening, export, collecting paths and validating files), not time remaining. Failed tasks keep their last percentage; other files continue. Detailed Blender output is saved in each task's log folder, displayed after the run.

Use `max_parallel: 2` or more only when scenes export to distinct files, and allow enough RAM for each Blender process. Repeated instances of the same `.blend` file run sequentially, but shared output paths between different scenes are not detected.

<sub>TODO: Remove the unused legacy Blender scripts.</sub>
<br><sub>TODO: Add asset exports to isolated temporary folders.</sub>
<br><sub>TODO: Add configurable preparation scripts before Blender exports / Unreal imports.</sub>

## Additional Notes

You can join my Discord server for more information or if you need help.  

Discord [<img src="https://github.com/xavier150/Blender-Mass-Export-For-Unreal/wiki/images/socials/discord_symbol_blurple.png" alt="Discord Icon" width="auto" height="12">](https://discord.gg/XuYeGCFtxa) ->
[BleuRaven side projects](https://discord.gg/XuYeGCFtxa)
