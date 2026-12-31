import os
import zipfile

import numpy as np
from stl import mesh

MESH_SUFFIXES = (".stl", ".3mf")

# In the order of the filament slots: white is 1, cyan is 4. The relief is white too.
PART_COLORS = {
    "white": "#FFFFFF",
    "yellow": "#FFE600",
    "magenta": "#EC008C",
    "cyan": "#00AEEF",
}

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
<Default Extension="config" ContentType="text/xml"/>
</Types>
"""
RELATIONSHIPS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="model" Target="/3D/3dmodel.model" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
"""
MODEL_HEAD = """<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
<metadata name="Application">Lumina</metadata>
<resources>"""
OBJECT = """<object id="{id}" type="model"{attributes}><mesh>
<vertices>
{vertices}
</vertices>
<triangles>
{triangles}
</triangles>
</mesh></object>"""
MODEL_TAIL = """</resources>
<build><item objectid="{id}"/></build>
</model>
"""


def save_mesh(mesh_obj: mesh.Mesh, path: str) -> None:
    """Saves a mesh as 3MF if the path ends in .3mf, and as STL otherwise.

    A 3MF file states its unit and is several times smaller. The folder is created
    if needed.
    """
    path = os.fspath(path)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if path.lower().endswith(".3mf"):
        write_3mf(mesh_obj, path)
    else:
        mesh_obj.save(path)


def write_3mf(mesh_obj: mesh.Mesh, path: str) -> None:
    write_package(
        path, [MODEL_HEAD, object_xml(1, mesh_obj.vectors), MODEL_TAIL.format(id=1)]
    )


def save_color_3mf(parts: dict[str, mesh.Mesh], path: str) -> None:
    """Saves the parts of a color lithophane as one object in a 3MF file.

    Every part has its name and color, so a slicer can give it its own filament.
    Slots are 1 white, 2 yellow, 3 magenta and 4 cyan.
    """
    path = os.fspath(path)
    if not path.lower().endswith(".3mf"):
        raise ValueError("A color lithophane needs a .3mf file. STL has no colors.")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    origin = np.min([part.vectors.min(axis=(0, 1)) for part in parts.values()], axis=0)
    # Ids: 1 for the colors, then one for each part, then the object that joins them.
    whole = len(parts) + 2
    materials = "".join(
        f'<base name="{name}" displaycolor="{PART_COLORS[filament_of(name)]}"/>'
        for name in parts
    )
    model = [MODEL_HEAD, f'<basematerials id="1">{materials}</basematerials>']
    for number, (name, part) in enumerate(parts.items()):
        attributes = f' name="{name}" pid="1" pindex="{number}"'
        model.append(object_xml(number + 2, part.vectors - origin, attributes))
    components = "".join(f'<component objectid="{id}"/>' for id in range(2, whole))
    model.append(
        f'<object id="{whole}" type="model" name="Color lithophane">'
        f"<components>{components}</components></object>"
    )
    model.append(MODEL_TAIL.format(id=whole))
    write_package(path, model, filament_table(parts, whole))


def filament_of(part: str) -> str:
    return "white" if part == "relief" else part


def filament_table(parts: dict[str, mesh.Mesh], whole: int) -> str:
    """Tells Bambu Studio and slicers based on it which filament prints each part.

    They do not read this from the colors in the model. Other slicers ignore it.
    """
    slots = list(PART_COLORS)
    rows = "".join(
        f'<part id="{number + 2}" subtype="normal_part">'
        f'<metadata key="name" value="{name}"/>'
        f'<metadata key="extruder" value="{slots.index(filament_of(name)) + 1}"/></part>'
        for number, name in enumerate(parts)
    )
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n<config><object id="{whole}">'
        '<metadata key="name" value="Color lithophane"/>'
        f'<metadata key="extruder" value="1"/>{rows}</object></config>'
    )


def object_xml(id: int, vectors: np.ndarray, attributes: str = "") -> str:
    vertices, triangles = shared_vertices(vectors, keep_position=bool(attributes))
    return OBJECT.format(
        id=id,
        attributes=attributes,
        vertices="\n".join(
            '<vertex x="%.10g" y="%.10g" z="%.10g"/>' % tuple(point)
            for point in vertices.tolist()
        ),
        triangles="\n".join(
            '<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(corners)
            for corners in triangles.tolist()
        ),
    )


def write_package(path: str, model: list[str], settings: str = "") -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("[Content_Types].xml", CONTENT_TYPES)
        package.writestr("_rels/.rels", RELATIONSHIPS)
        package.writestr("3D/3dmodel.model", "".join(model))
        if settings:
            package.writestr("Metadata/model_settings.config", settings)


def shared_vertices(
    vectors: np.ndarray, keep_position: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """Turns separate triangles into a list of points and indices into it.

    Points are rounded to 0.001 mm and moved so that every coordinate is positive,
    as 3MF recommends. keep_position leaves them where they are.
    """
    points = np.rint(vectors.reshape(-1, 3).astype(np.float64) * 1000).astype(np.int64)
    offset = points.min(axis=0)
    points -= offset
    # One number per point is much faster to compare than three.
    _, spread_y, spread_z = (int(size) + 1 for size in points.max(axis=0))
    keys = (points[:, 0] * spread_y + points[:, 1]) * spread_z + points[:, 2]
    _, first, index = np.unique(keys, return_index=True, return_inverse=True)
    if keep_position:
        points += offset
    return points[first] / 1000, index.reshape(-1, 3)
