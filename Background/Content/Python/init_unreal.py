"""Set Medium for this editor process after Unreal loads its scalability callbacks."""
import unreal


def _pp_start_medium():
    system = unreal.SystemLibrary
    args = system.get_command_line().lower()
    if not unreal.is_editor() or "-run=" in args or system.parse_param(args, "game"):
        return

    def apply_once(_dt):
        unreal.unregister_slate_post_tick_callback(handle)
        editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        world = editor.get_editor_world() if editor else None
        if not world:
            unreal.log_warning("Pest & Pesto | No editor world. Check Medium scalability.")
            return
        # Individual console values avoid saving a user-wide scalability preset.
        for group in ("ViewDistance", "AntiAliasing", "Shadow", "GlobalIllumination",
                      "Reflection", "PostProcess", "Texture", "Effects", "Foliage",
                      "Shading", "Landscape"):
            system.execute_console_command(world, f"sg.{group}Quality 1")

        # Editor preview only. Runtime World Partition streaming is independent.
        import valley_review
        valley_review.install()

    handle = unreal.register_slate_post_tick_callback(apply_once)


_pp_start_medium()
