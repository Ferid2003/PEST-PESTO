"""Makes the sound groups behind the volume sliders of the settings menu, and sorts the sounds into them.

Run it in the editor with Play stopped:  import setup_settings; setup_settings.run()
Safe to run again. A sound that isn't listed here stays in the engine's own group, so only
"Everything" changes it: add new sounds to GROUPS. The group names are in Content/Data/settings.json.
"""
import unreal

FOLDER = "/Game/Audio"
SOUNDS = "/Game/Combat/Audio"
MIX = "SM_Settings"
GROUPS = {
    "SC_Guns": ["S_Gun_AR", "S_Gun_Marksman", "S_Gun_SMG", "S_Gun_Shotgun", "S_Empty", "S_Reload", "S_ReloadDone", "S_HitHead",
                "S_HitMarker", "S_KillConfirm", "S_Melee", "S_ShieldBreak", "S_Player_Hurt", "S_Downed"],
    "SC_Enemies": ["S_Enemy_Death", "S_Enemy_Growl", "S_Enemy_Roar", "S_Enemy_Spit"],
    "SC_World": ["S_ChestOpen", "S_PortalWhoosh", "S_WaveHorn", "S_Victory"],
}


def _asset(name, asset_class, factory):
    path = f"{FOLDER}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    made = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, FOLDER, asset_class, factory)
    if not made:
        raise RuntimeError(f"can't make {path}")
    unreal.EditorAssetLibrary.save_loaded_asset(made)
    return made


def run():
    _asset(MIX, unreal.SoundMix, unreal.SoundMixFactory())
    missing = []
    for group, names in GROUPS.items():
        sound_class = _asset(group, unreal.SoundClass, unreal.SoundClassFactory())
        for name in names:
            sound = unreal.load_asset(f"{SOUNDS}/{name}")
            if not sound:
                missing.append(name)
            elif sound.get_editor_property("sound_class_object") != sound_class:
                sound.set_editor_property("sound_class_object", sound_class)
                unreal.EditorAssetLibrary.save_loaded_asset(sound)
    listed = {name for names in GROUPS.values() for name in names}
    found = {path.rsplit("/", 1)[-1].split(".")[0] for path in unreal.EditorAssetLibrary.list_assets(SOUNDS, recursive=True)}
    other = sorted(name for name in found - listed if name.startswith("S_"))
    unreal.log(f"setup_settings: {len(listed) - len(missing)} sounds sorted. Missing: {missing or 'none'}. Not in a group: {other or 'none'}.")
