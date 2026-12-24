"""A made-up three-storey tower, only for testing the enemy brain on a vertical map. Metres, not part of the game."""
boxes, ramps, kit, lights = [], [], [], []


def box(name, x0, x1, y0, y1, z0, z1):
    boxes.append(dict(name=name, min=(x0, y0, z0), max=(x1, y1, z1)))


box("Ground", -20, 20, -20, 20, -1, 0)
for n, (x0, x1, y0, y1) in dict(N=(-20, 20, 20, 21), S=(-20, 20, -21, -20), W=(-21, -20, -21, 21), E=(20, 21, -21, 21)).items():
    box("Wall" + n, x0, x1, y0, y1, 0, 14)
# Second storey: a ring 4 m up. Third: a platform 8 m up with two bridges down to the ring.
box("RingN", -14, 14, 9, 14, 3.5, 4); box("RingS", -14, 14, -14, -9, 3.5, 4)
box("RingW", -14, -9, -9, 9, 3.5, 4); box("RingE", 9, 14, -9, 9, 3.5, 4)
box("Top", -5, 5, -5, 5, 7.5, 8)
for x in (-13.5, 13.5):
    for y in (-13.5, 13.5):
        box(f"Post{x}{y}", x - 0.5, x + 0.5, y - 0.5, y + 0.5, 0, 3.5)
for x in (-4.5, 4.5):
    for y in (-4.5, 4.5):
        box(f"Leg{x}{y}", x - 0.5, x + 0.5, y - 0.5, y + 0.5, 0, 7.5)
box("CoverA", -2, 2, -17.5, -16.5, 0, 1.2); box("CoverB", -2, 2, 2.5, 3.5, 8, 9.2)


def ramp(name, low, high, width):
    ramps.append(dict(name=name, low=low, high=high, width=width, thickness=0.4))


ramp("Up1", (-17, -8, 0), (-17, 4, 4), 4); box("Landing1", -19, -14, 4, 9, 3.5, 4)
ramp("Up2", (17, 8, 0), (17, -4, 4), 4); box("Landing2", 14, 19, -9, -4, 3.5, 4)
ramp("Up3", (-3, 13.9, 4), (-3, 5, 8), 3)
ramp("Up4", (3, -13.9, 4), (3, -5, 8), 3)
player_starts = [(0, -18.5, 0), (3, -18.5, 0)]
enemy_spawns = [(-17, 17, 0), (17, 17, 0), (17, -17, 0), (-17, -17, 0), (0, 12, 4), (12, 0, 4), (-12, 0, 4), (0, 0, 0)]
