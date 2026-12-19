"""Load the authored review groups when the editor opens the partitioned valley."""
import unreal

WORLD = "/Game/Valley/Maps/L_Valley.L_Valley"


def _load_once(_dt):
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    world = editor.get_editor_world()
    if world and world.get_path_name() == WORLD and not editor.get_game_world():
        wp = unreal.WorldPartitionBlueprintLibrary
        groups = [desc.guid for desc in wp.get_actor_descs() or []
                  if str(desc.folder_path).startswith("Valley/")]
        if groups:
            wp.load_actors(groups)
            unreal.log(f"Valley review loaded {len(groups)} authored actors in the editor.")
    return False


def _opened(filename, as_template):
    if not as_template and "L_Valley" in filename:
        unreal.register_ticker_callback(_load_once, 0.1)


def install():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    levels.on_map_opened.add_callable_unique(_opened)
    _load_once(0.0)
