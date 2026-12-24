"""Makes players walk on the ground they see in L_Valley.

Found 2026-12-24: "A01  Limestone valley" draws the current land but collides with an older version of it, up to 2.7 m off
near the mill. The land was reshaped after its collision was made, and the old collision was saved with the actor.

In the editor, with L_Valley open, saved, and Play stopped:
  import valley_ground as g
  g.backup()       # copies the map's files to Saved/ValleyGround and returns the folder
  g.check()        # changes nothing: drawn against walkable height for the land, the roads and every other valley mesh with collision
  g.fix()          # makes the collision again from the drawn mesh, for the meshes that are off
  g.check()        # must no longer list the land or the roads
  g.settle()       # the three mushroom spots were placed on the old land: moves only their height
  g.floating()     # what still stands above or below the land. Should be empty
Then save, open the map again, and run check() and floating() once more: the save is where it went wrong before.
Undo before saving: open the map again without saving. After saving: undo_steps() prints how to put the copy back.
Don't run farm_setup.build() for this. It makes every farm object anew, and crops already planted in a saved game are lost.
"""
import os
import shutil

import unreal

LAND = "A01  Limestone valley"
FAR = 100000.0
MAP = "Valley/Maps/L_Valley"
AREA = (-9200, -2500, -3600, 4200)      # farm and trattoria, the same part farm_setup.py loads
PARTS = ("", "__ExternalActors__/", "__ExternalObjects__/")
_wrong = []


def _actors(cls=unreal.Actor):
    level = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    if level != "L_Valley":
        raise RuntimeError(f"Open L_Valley first, this is {level}")
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first")
    return [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, cls)]


def _walk(comp, x, y):
    """Height of a component's own collision at x, y, or None. Nothing else in the level can get in the way."""
    hit = comp.line_trace_component(unreal.Vector(x, y, FAR), unreal.Vector(x, y, -FAR), True, False, False)
    return hit[0].z if hit else None


def _folder(path): return unreal.Paths.convert_relative_path_to_full(path)


def backup():
    """Copies the saved map to Saved/ValleyGround/<time> and returns that folder. Save the map first."""
    _actors()
    dirty = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    if dirty:
        raise RuntimeError(f"Save the map first, {len(dirty)} parts of it have changes")
    content = _folder(unreal.Paths.project_content_dir())
    target = "%sValleyGround/%s" % (_folder(unreal.Paths.project_saved_dir()), unreal.DateTime.now().to_string().replace(":", "."))
    size = 0
    for part in PARTS:
        source = f"{content}{part}{MAP}" + ("" if part else ".umap")
        if part and os.path.isdir(source):
            shutil.copytree(source, f"{target}/{part}{MAP}")
        elif not part:
            os.makedirs(os.path.dirname(f"{target}/{MAP}"))
            shutil.copy2(source, f"{target}/{MAP}.umap")
    for folder, _, files in os.walk(target):
        size += sum(os.path.getsize(os.path.join(folder, f)) for f in files)
    unreal.log(f"Map copied to {target}, {size / 1e6:.0f} MB")
    return target


def undo_steps(copy):
    """Prints how to put a copy made by backup() back. The editor holds the map's files open, so this can't run in it."""
    content = _folder(unreal.Paths.project_content_dir())
    win = lambda path: path.replace("/", "\\")                         # robocopy takes a forward slash for an option
    lines = ["Close the editor first. This also takes back everything else that was saved in L_Valley since the copy. In PowerShell:"]
    lines += [f'robocopy "{win(copy + "/" + p + MAP)}" "{win(content + p + MAP)}" /MIR' for p in PARTS[1:] if os.path.isdir(f"{copy}/{p}{MAP}")]
    lines.append(f'Copy-Item "{win(copy + "/" + MAP)}.umap" "{win(content + MAP)}.umap" -Force')
    unreal.log("\n".join(lines))
    return lines


def _load():
    """The map streams, so this brings in the land, the roads and what stands around the farm and the trattoria."""
    x0, x1, y0, y1 = AREA
    found = unreal.WorldPartitionBlueprintLibrary.get_actor_descs()
    unreal.WorldPartitionBlueprintLibrary.load_actors([d.guid for d in found or [] if d.bounds.min.x < x1 and d.bounds.max.x > x0 and d.bounds.min.y < y1 and d.bounds.max.y > y0])


def _land():
    for a, c in _solid():
        if a.get_actor_label() == LAND:
            return c
    raise RuntimeError(f"{LAND} is not loaded, or has no collision")


def _solid():
    for a in _actors(unreal.DynamicMeshActor):
        c = a.get_dynamic_mesh_component()
        if c.get_collision_enabled() != unreal.CollisionEnabled.NO_COLLISION and c.get_dynamic_mesh().get_triangle_count():
            yield a, c


def check(limit=5.0, points=2000):
    """[(actor, points compared, points off by more than `limit` cm, worst cm)], worst first. Compares at the mesh's own vertices.
    Only the land and the roads are open to the sky everywhere, so for other meshes a hit above the vertex is not a fault.
    Road strips lie up to 9 cm above each other where they cross."""
    query, rows = unreal.GeometryScript_MeshQueries, []
    _wrong.clear()
    _actors()
    _load()
    _land()
    for a, c in _solid():
        mesh, tf, name = c.get_dynamic_mesh(), c.get_world_transform(), a.get_actor_label()
        count = query.get_num_vertex_ids(mesh)
        open_sky, off, worst, seen = name.startswith(("A01", "A05")), 0, 0.0, 0
        for i in range(0, count, max(1, count // points)):
            p = query.get_vertex_position(mesh, i)
            p = tf.transform_location(p[0] if isinstance(p, tuple) else p)
            z = _walk(c, p.x, p.y)
            if z is None:
                continue                                              # on the very edge a ray can slip past
            seen += 1
            d = p.z - z
            if (abs(d) if open_sky else d) > (limit if name.startswith("A01") else limit + 5):
                off += 1
                worst = d if abs(d) > abs(worst) else worst
        # one stray vertex under an edge is not a fault, a stale collision shows up in many places
        if off > max(2, seen * 0.005) or not seen:
            rows.append((name, seen, off, round(worst, 1)))
            _wrong.append(c)
    rows.sort(key=lambda r: -abs(r[3]))
    for r in rows:
        unreal.log_warning("Ground: %s: %d of %d points off, worst %s cm" % (r[0], r[2], r[1], r[3]) if r[1] else f"Ground: {r[0]} has no collision to hit")
    unreal.log(f"Ground check: {len(rows)} meshes off")
    return rows


def fix():
    """Makes the collision again for the meshes the last check() found. Saving is a separate step, after a second check()."""
    if not _wrong:
        raise RuntimeError("Nothing to fix. Run check() first")
    for c in _wrong:
        c.get_owner().modify()
        c.modify()
        c.set_editor_property("use_async_cooking", False)              # so the next check sees the new collision
        c.update_collision(False)
    return len(_wrong)


def settle():
    """Puts the mushroom spots on the land, straight up or down: [(actor, old height, new height)]. The actors stay the same ones, so saved games still find them."""
    check()
    if _land() in _wrong:
        raise RuntimeError("The land is still off. Run fix() first")
    moved = []
    for a in _actors():
        if a.get_actor_label().startswith("Forage_Mushroom"):
            p = a.get_actor_location()
            z = _walk(_land(), p.x, p.y)
            if z is not None and abs(z - p.z) > 0.5:
                a.modify()
                a.set_actor_location(unreal.Vector(p.x, p.y, z), False, True)
                moved.append((a.get_actor_label(), round(p.z, 1), round(z, 1)))
    return moved


def floating(limit=10.0):
    """[(actor, cm above the land)] for the farm's objects and the start points. Negative is sunk in.
    Left out, because they are not meant to stand on the land: plots on the raised beds, the zone boxes, and the windmill's use area."""
    land, rows = _land(), []
    for a in _actors():
        label = a.get_actor_label()
        start = isinstance(a, unreal.PlayerStart)
        if not (start or str(a.get_folder_path()).startswith("Valley/Farming")) or label.startswith(("Orto_Plot", "Zone_", "Farm_Mill")):
            continue
        p = a.get_actor_location()
        foot = p.z - (a.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height() if start else 0)
        z = _walk(land, p.x, p.y)
        if z is not None and abs(foot - z) > limit:
            rows.append((label, round(foot - z, 1)))
    rows.sort(key=lambda r: -abs(r[1]))
    return rows
