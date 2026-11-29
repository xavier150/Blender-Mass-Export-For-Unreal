# Blender Mass Export For Unreal

A script to batch-export multiple assets from a Blender file to Unreal Engine using the [Blender-For-UnrealEngine addon](https://github.com/xavier150/Blender-For-UnrealEngine-Addons).

![Export results in the VS Code terminal](https://github.com/xavier150/Blender-Mass-Export-For-Unreal/wiki/images/terminal_result.png)

## Configuration

Run `python run_blender_multi_export.py` and enter the path of a JSON configuration file. A configuration can be either a meta configuration or an export configuration. Paths in a JSON file can be absolute or relative to that JSON file's directory.

A meta configuration groups independent export configurations:

```json
{
  "config_title": "Blender Multi Export",
  "config_paths": ["rigs.json", "animations.json", "others.json"]
}
```

An export configuration contains jobs. Each job specifies its export type and the exact `.blend` files to export:

```json
{
  "config_title": "Rigs",
  "export_jobs": [
    {
      "job_title": "Cobble Rigs",
      "specific_file_paths": ["../../Characters/Cobble_Character/Rig/v4/Cobble.blend"],
      "export_type": "SKELETAL_MESH"
    }
  ]
}
```

Replace the example path with an existing file. Valid export types are `SKELETAL_MESH`, `STATIC_MESH`, `ANIMATIONS`, and `TEST` (which runs a test script instead of an export). Empty job lists and file lists are allowed. The program displays a menu to select all jobs or one job; a meta configuration also allows selecting a configuration. File existence is checked before exporting. A selection with no files does not start an export.

The output folder and Blender executable remain configured in Python. **The output folder is cleared before each export.** `ImportAssetData.json` is generated export data, not a configuration file.

## Blender scripts

The scripts `animation_blender_script.py`, `skeletal_mesh_blender_script.py`, `static_mesh_blender_script.py`, and `test_blender_script.py` are legacy and are still used by the current export types. The new `export_blender_script.py` is a minimal script prepared for future use; it does not yet configure the output folder or replace the legacy scripts.

@TODO: Remove the export types and migrate away from the legacy scripts in a future update.

## Additional Notes

You can join my Discord server for more information or if you need help.  

Discord [<img src="https://github.com/xavier150/Blender-Mass-Export-For-Unreal/wiki/images/socials/discord_symbol_blurple.png" alt="Discord Icon" width="auto" height="12">](https://discord.gg/XuYeGCFtxa) ->
[BleuRaven side projects](https://discord.gg/XuYeGCFtxa)
