# Blender Mass Export For Unreal

A script to batch-export multiple assets from  multiple Blender files to Unreal Engine using the [Blender-For-UnrealEngine addon](https://github.com/xavier150/Blender-For-UnrealEngine-Addons).

![Export results in the VS Code terminal](https://github.com/xavier150/Blender-Mass-Export-For-Unreal/wiki/images/terminal_result.png)

For the moment it work only with Blender For Unreal Engine 4.4.9 and after.

## Configuration

Run `python run_blender_multi_export.py` and enter the path of a JSON configuration file. A configuration can be either a meta configuration or an export configuration. Paths in a JSON file can be absolute or relative to that JSON file's directory.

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
      "specific_file_paths": ["../../Characters/Cobble_Character/Rig/v4/Cobble.blend"]
    }
  ]
}
```

Job options:

| Parameter | Values | Description |
|---|---|---|
| `job_title` | String (required) | Job name displayed in the menu. |
| `specific_file_paths` | Array of `.blend` paths (required) | Exact files to export; absolute or relative to the configuration file. |
| `remove_selection_filter` | `true` / `false` (optional; default `false`) | Set `bpy.context.scene.bfu_export_selection_filter` to `'default'` before exporting. When `false`, preserve the scene's saved filter. |

Replace the example path with an existing file. Empty job lists and file lists are allowed. The program displays a menu to select all jobs or one job; a meta configuration also allows selecting a configuration. File existence is checked before exporting. A selection with no files does not start an export.

The temporary working folder and Blender executable remain configured in Python. **The temporary working folder is cleared before each export.** Export destinations remain those saved in each Blender scene. `ImportAssetData.json` is generated export data, not a configuration file.

## TODO

All jobs now use `export_blender_script.py`, which calls the add-on's export operator using the settings saved in the Blender scene. It does not override export categories or output paths. The scripts `animation_blender_script.py`, `skeletal_mesh_blender_script.py`, `static_mesh_blender_script.py`, and `test_blender_script.py` are legacy and are no longer used.

After exporting, the script calls `bpy.ops.object.get_export_paths()` and captures its printed JSON. The two absolute paths (`import_asset_data_path` and `import_asset_script_path`) are passed to the runner through `export_paths.json` in the temporary task folder. Statistics and Unreal import commands use these actual paths, including the script's configured name. `MISSING_DATA` means the path report is missing or invalid, or one of the two reported files does not exist.

## Additional Notes

You can join my Discord server for more information or if you need help.  

Discord [<img src="https://github.com/xavier150/Blender-Mass-Export-For-Unreal/wiki/images/socials/discord_symbol_blurple.png" alt="Discord Icon" width="auto" height="12">](https://discord.gg/XuYeGCFtxa) ->
[BleuRaven side projects](https://discord.gg/XuYeGCFtxa)
