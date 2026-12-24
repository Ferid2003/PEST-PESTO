"""Makes players walk on the ground they see in L_Valley.

Found 2026-12-24: "A01  Limestone valley" draws the current land but collides with an older version of it, up to 2.7 m off
near the mill. The land was reshaped after its collision was made, and the old collision was saved with the actor.

In the editor, with L_Valley open and Play stopped:
  import valley_ground as g
  g.check()        # changes nothing: drawn against walkable height for the land, the roads and every other valley mesh with collision
  g.fix()          # makes the collision again from the drawn mesh, for the meshes that are off
  g.check()        # must be empty. Then save, open the map again and check once more: the save is where it went wrong before
  g.floating()     # plots, start points and markers that now stand above or below the ground, because they were placed on the old one
"""
import unreal

LAND = "A01  Limestone valley"
FAR = 100000.0
_wrong = []


def _actors(cls=unreal.Actor):
    level = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    if level != "L_Valley":
        raise RuntimeError(f"Open L_Valley first, this is {level}")
    return [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, cls)]


def _walk(comp, x, y):
    """Height of a component's own collision at x, y, or None. Nothing else in the level can get in the way."""
    hit = comp.line_trace_component(unreal.Vector(x, y, FAR), unreal.Vector(x, y, -FAR), True, False, False)
    return hit[0].z if hit else None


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


def floating(limit=10.0):
    """[(actor, cm above the land)] for things placed by a trace on the land. Negative is sunk in. Farm plots: run farm_setup.build() again."""
    land = next(c for a, c in _solid() if a.get_actor_label() == LAND)
    rows = []
    for a in _actors():
        folder = str(a.get_folder_path())
        if not (folder.startswith("Valley/Farming") or isinstance(a, (unreal.PlayerStart, unreal.TargetPoint))):
            continue
        p = a.get_actor_location()
        foot = p.z - (a.get_editor_property("capsule_component").get_scaled_capsule_half_height() if isinstance(a, unreal.PlayerStart) else 0)
        z = _walk(land, p.x, p.y)
        if z is not None and abs(foot - z) > limit:
            rows.append((a.get_actor_label(), round(foot - z, 1)))
    rows.sort(key=lambda r: -abs(r[1]))
    return rows
