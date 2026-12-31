import numpy as np
from stl import mesh

from .stl_service import mesh_from_faces

SEGMENTS = 180  # points around a full circle

BASE_FLOOR_MM = 3.0
BASE_PLUG_MM = 8.0
BASE_MIN_WALL_MM = 2.0

MOUNT_WALL_MM = 2.4
MOUNT_FLOOR_MM = 2.0
MOUNT_HEIGHT_MM = 12.0
MOUNT_OPENING_DEG = 100.0


def tealight_base(
    shade_diameter_mm: float,
    light_diameter_mm: float = 38.0,
    tolerance_mm: float = 0.3,
    lip_mm: float = 6.0,
) -> mesh.Mesh:
    """Builds a base that holds an LED tea light inside a cylinder lithophane.

    The shade slides over a raised plug and rests on the lip around it. The light
    sits in a recess in the middle of the plug.

    Args:
        shade_diameter_mm (float): Inner diameter of the cylinder.
        light_diameter_mm (float, optional): Diameter of the tea light. Defaults to 38.0.
        tolerance_mm (float, optional): Gap on each side of the shade and the light. Defaults to 0.3.
        lip_mm (float, optional): How far the base reaches past the inside of the shade. Defaults to 6.0.

    Returns:
        mesh.Mesh: Closed mesh, ready to print flat side down.
    """
    if shade_diameter_mm <= 0 or light_diameter_mm <= 0 or lip_mm <= 0:
        raise ValueError("Diameters and lip_mm must be positive numbers.")
    if tolerance_mm < 0:
        raise ValueError("tolerance_mm cannot be negative.")

    lip = shade_diameter_mm / 2 + lip_mm
    plug = shade_diameter_mm / 2 - tolerance_mm
    recess = light_diameter_mm / 2 + tolerance_mm
    if plug - recess < BASE_MIN_WALL_MM:
        needed = 2 * (recess + BASE_MIN_WALL_MM + tolerance_mm)
        raise ValueError(
            f"A {light_diameter_mm:g} mm light needs a shade with an inner diameter "
            f"of at least {needed:.1f} mm."
        )

    top = BASE_FLOOR_MM + BASE_PLUG_MM
    # Outline from the center of the underside to the center of the recess
    profile = [
        (lip, 0.0),
        (lip, BASE_FLOOR_MM),
        (plug, BASE_FLOOR_MM),
        (plug, top),
        (recess, top),
        (recess, BASE_FLOOR_MM),
    ]
    angles = np.linspace(0, 2 * np.pi, SEGMENTS, endpoint=False)
    rings = [
        np.column_stack([r * np.cos(angles), r * np.sin(angles), np.full(SEGMENTS, z)])
        for r, z in profile
    ]
    centers = [[0.0, 0.0, 0.0], [0.0, 0.0, BASE_FLOOR_MM]]
    vertices = np.concatenate([*rings, centers])
    bottom_center, recess_center = len(vertices) - 2, len(vertices) - 1

    here = np.arange(SEGMENTS)
    after = np.roll(here, -1)
    faces = [np.column_stack([np.full(SEGMENTS, bottom_center), after, here])]
    for ring in range(len(profile) - 1):
        low, high = ring * SEGMENTS, (ring + 1) * SEGMENTS
        faces.append(np.column_stack([here + low, after + low, after + high]))
        faces.append(np.column_stack([here + low, after + high, here + high]))
    last = (len(profile) - 1) * SEGMENTS
    faces.append(
        np.column_stack([np.full(SEGMENTS, recess_center), here + last, after + last])
    )
    return mesh_from_faces(vertices, np.concatenate(faces))


def nightlight_mount(
    socket_diameter_mm: float,
    panel_thickness_mm: float = 5.0,
    width_mm: float = 40.0,
    tolerance_mm: float = 0.3,
) -> mesh.Mesh:
    """Builds a clip that holds a flat panel in front of a nightlight.

    A springy C-shaped ring snaps around the round lamp holder. The panel stands
    in a slot in front of it. Nightlights differ, so measure the lamp holder.

    Args:
        socket_diameter_mm (float): Outer diameter of the lamp holder.
        panel_thickness_mm (float, optional): Panel thickness at its bottom edge, frame included. Defaults to 5.0.
        width_mm (float, optional): Width of the slot. Defaults to 40.0.
        tolerance_mm (float, optional): Gap on each side of the lamp holder and the panel. Defaults to 0.3.

    Returns:
        mesh.Mesh: Closed mesh, ready to print flat side down.
    """
    if socket_diameter_mm <= 0 or panel_thickness_mm <= 0 or width_mm <= 0:
        raise ValueError("socket, panel and width sizes must be positive numbers.")
    if tolerance_mm < 0:
        raise ValueError("tolerance_mm cannot be negative.")

    inner = socket_diameter_mm / 2 + tolerance_mm
    outer = inner + MOUNT_WALL_MM
    # Where the ring meets the straight wall behind the panel
    joint = np.arccos(inner / outer)
    half_width = width_mm / 2
    if half_width <= outer * np.sin(joint):
        needed = 2 * outer * np.sin(joint)
        raise ValueError(
            f"width_mm must be more than {needed:.1f} mm for this lamp holder."
        )

    def arc(radius, start, end):
        # Angles are measured from +y, clockwise.
        steps = max(2, int(abs(end - start) / (2 * np.pi) * SEGMENTS))
        t = np.linspace(start, end, steps)
        return [(radius * np.sin(a), radius * np.cos(a)) for a in t]

    tip = np.pi - np.radians(MOUNT_OPENING_DEG) / 2
    back = outer
    front = back + panel_thickness_mm + 2 * tolerance_mm
    edge = front + MOUNT_WALL_MM

    def bar(low, high):
        return [
            (half_width, low),
            (half_width, high),
            (-half_width, high),
            (-half_width, low),
        ]

    clip = bar(inner, back)
    clip += arc(outer, -joint, -tip) + arc(inner, -tip, tip) + arc(outer, tip, joint)
    return stepped_solid(
        tall=[clip, bar(front, edge)],
        short=[bar(back, front)],
        tall_mm=MOUNT_HEIGHT_MM,
        short_mm=MOUNT_FLOOR_MM,
    )


def stepped_solid(tall, short, tall_mm: float, short_mm: float) -> mesh.Mesh:
    """Extrudes counterclockwise polygons that share edges to two heights.

    Every outside wall is split at the lower height, so walls of tall and short
    parts meet edge to edge.
    """
    polygons = [[tuple(np.round(p, 6)) for p in polygon] for polygon in tall + short]
    points = sorted({p for polygon in polygons for p in polygon})
    index = {p: i for i, p in enumerate(points)}
    count = len(points)
    vertices = np.concatenate(
        [np.column_stack([points, np.full(count, z)]) for z in (0.0, short_mm, tall_mm)]
    )

    loops = [[index[p] for p in polygon] for polygon in polygons]
    edges = [list(zip(loop, loop[1:] + loop[:1])) for loop in loops]

    faces: list[tuple[int, int, int]] = []

    def walls(sides, level):
        for a, b in sides:
            low_a, low_b = a + level * count, b + level * count
            faces.append((low_a, low_b, low_b + count))
            faces.append((low_a, low_b + count, low_a + count))

    every_edge = {edge for sides in edges for edge in sides}
    walls([(a, b) for a, b in every_edge if (b, a) not in every_edge], level=0)
    for number, loop in enumerate(loops):
        is_tall = number < len(tall)
        if is_tall:
            walls(edges[number], level=1)
        cap = (2 if is_tall else 1) * count
        for a, b, c in triangulate(points, loop):
            faces.append((a + cap, b + cap, c + cap))
            faces.append((c, b, a))
    return mesh_from_faces(vertices, np.array(faces))


def triangulate(points, loop: list[int]) -> list[tuple[int, int, int]]:
    """Splits a simple counterclockwise polygon into triangles by ear clipping."""

    def cross(o, a, b):
        (ox, oy), (ax, ay), (bx, by) = points[o], points[a], points[b]
        return (ax - ox) * (by - oy) - (ay - oy) * (bx - ox)

    def is_ear(a, b, c):
        if cross(a, b, c) <= 1e-9:
            return False
        return not any(
            cross(a, b, p) >= 0 and cross(b, c, p) >= 0 and cross(c, a, p) >= 0
            for p in rest
            if p not in (a, b, c)
        )

    rest = list(loop)
    triangles = []
    while len(rest) > 3:
        for i, b in enumerate(rest):
            a, c = rest[i - 1], rest[(i + 1) % len(rest)]
            if is_ear(a, b, c):
                triangles.append((a, b, c))
                del rest[i]
                break
        else:
            raise ValueError("The outline crosses itself and cannot be meshed.")
    triangles.append(tuple(rest))
    return triangles
