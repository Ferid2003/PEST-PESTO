"""Combat effects: soft edges for M_Combat_FX and calmer muzzle, tracer and impact brightness.

Re-runnable. Stop Play first, then: import combat_fx; combat_fx.build()
"""
import unreal

MATERIALS = "/Game/Combat/Materials"
STRENGTH = {"MI_FX_Muzzle": 5.0, "MI_FX_Tracer": 5.0, "MI_FX_Impact": 14.0}
FLASH_SCALE = (0.18, 0.07, 0.05)   # a stretched flame that a random roll turns every shot


def build():
    mel, eal = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
    mat = unreal.load_asset(f"{MATERIALS}/M_Combat_FX")
    emissive = unreal.MaterialProperty.MP_EMISSIVE_COLOR
    top = mel.get_material_property_input_node(mat, emissive)
    if "soft edge" not in str(top.get_editor_property("desc")):
        new = lambda cls, x, y: mel.create_material_expression(mat, cls, x, y)
        dot = new(unreal.MaterialExpressionDotProduct, -500, 400)
        mel.connect_material_expressions(new(unreal.MaterialExpressionPixelNormalWS, -750, 350), "", dot, "A")
        mel.connect_material_expressions(new(unreal.MaterialExpressionCameraVectorWS, -750, 480), "", dot, "B")
        flat = new(unreal.MaterialExpressionAbs, -350, 400)
        mel.connect_material_expressions(dot, "", flat, "")
        soft = new(unreal.MaterialExpressionPower, -200, 400)
        soft.set_editor_property("const_exponent", 2.5)
        mel.connect_material_expressions(flat, "", soft, "Base")
        out = new(unreal.MaterialExpressionMultiply, 0, 200)
        out.set_editor_property("desc", "soft edge: shapes fade out toward their outline")
        mel.connect_material_expressions(top, "", out, "A")
        mel.connect_material_expressions(soft, "", out, "B")
        mel.connect_material_property(out, "", emissive)
        mel.recompile_material(mat)
        eal.save_loaded_asset(mat, only_if_is_dirty=False)
    for name, value in STRENGTH.items():
        mi = unreal.load_asset(f"{MATERIALS}/{name}")
        mel.set_material_instance_scalar_parameter_value(mi, "Strength", value)
        eal.save_loaded_asset(mi, only_if_is_dirty=False)
    bp = unreal.load_asset("/Game/Combat/Blueprints/BP_CombatCharacter")
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    system = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    for handle in system.k2_gather_subobject_data_for_blueprint(bp):
        data = lib.get_data(handle)
        if str(lib.get_variable_name(data)) == "MuzzleFlash":
            lib.get_object_for_blueprint(data, bp).set_editor_property("relative_scale3d", unreal.Vector(*FLASH_SCALE))
    eal.save_loaded_asset(bp, only_if_is_dirty=False)
