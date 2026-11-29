# Blender Mass Export For Unreal

A script to batch-export assets from multiple Blender files to Unreal Engine using the [Blender-For-UnrealEngine addon](https://github.com/xavier150/Blender-For-UnrealEngine-Addons).

![Export results in the VS Code terminal](https://github.com/xavier150/Blender-Mass-Export-For-Unreal/wiki/images/terminal_result.png)

Requires Blender For Unreal Engine 4.4.9 or later.

## Usage

Run `python run_blender_multi_export.py` and enter the path of a JSON configuration file. Select a job or export all jobs.

Exports use the settings and output paths saved in each Blender scene. After exporting, copy the `py "..."` commands displayed at the bottom into the Unreal Editor console.

## Configuration

A configuration can be either a meta configuration or an export configuration. File paths can be absolute or relative to the JSON file's directory.

A meta configuration groups independent export configurations:

```json
{
  "config_title": "Blender Multi Export",
  "config_paths": ["rigs.json", "animations.json", "others.json"]
}
```

An export configuration contains jobs. Each job specifies the exact `.blend` files to export:

```json
{
  "config_title": "Rigs",
  "export_jobs": [
    {
      "job_title": "Cobble Rigs",
      "remove_selection_filter": false,
      "specific_file_paths": ["Assets/Cobble.blend"]
    }
  ]
}
```

Job options:

| Parameter | Values | Description |
|---|---|---|
| `job_title` | String (required) | Job name displayed in the menu. |
| `specific_file_paths` | Array of `.blend` paths (required) | Exact files to export; absolute or relative to the configuration file. |
| `remove_selection_filter` | `true` / `false` (optional; default `false`) | Remove the scene's export selection restriction. When `false`, preserve its saved filter. |

Replace the example path with an existing `.blend` file. Empty job and file lists are allowed; a selection with no files does not start an export.

<sub>TODO: Remove the unused legacy Blender scripts.</sub>

## Additional Notes

You can join my Discord server for more information or if you need help.  

Discord [<img src="https://github.com/xavier150/Blender-Mass-Export-For-Unreal/wiki/images/socials/discord_symbol_blurple.png" alt="Discord Icon" width="auto" height="12">](https://discord.gg/XuYeGCFtxa) ->
[BleuRaven side projects](https://discord.gg/XuYeGCFtxa)
