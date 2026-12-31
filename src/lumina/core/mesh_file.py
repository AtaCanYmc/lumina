import os
import zipfile

import numpy as np
from stl import mesh

MESH_SUFFIXES = (".stl", ".3mf")

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>
"""
RELATIONSHIPS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="model" Target="/3D/3dmodel.model" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
"""
MODEL = """<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
<metadata name="Application">Lumina</metadata>
<resources><object id="1" type="model"><mesh>
<vertices>
{vertices}
</vertices>
<triangles>
{triangles}
</triangles>
</mesh></object></resources>
<build><item objectid="1"/></build>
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
    vertices, triangles = shared_vertices(mesh_obj.vectors)
    model = MODEL.format(
        vertices="\n".join(
            '<vertex x="%.10g" y="%.10g" z="%.10g"/>' % tuple(point)
            for point in vertices.tolist()
        ),
        triangles="\n".join(
            '<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(corners)
            for corners in triangles.tolist()
        ),
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("[Content_Types].xml", CONTENT_TYPES)
        package.writestr("_rels/.rels", RELATIONSHIPS)
        package.writestr("3D/3dmodel.model", model)


def shared_vertices(vectors: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Turns separate triangles into a list of points and indices into it.

    Points are rounded to 0.001 mm and moved so that every coordinate is positive,
    as 3MF recommends.
    """
    points = np.rint(vectors.reshape(-1, 3).astype(np.float64) * 1000).astype(np.int64)
    points -= points.min(axis=0)
    # One number per point is much faster to compare than three.
    _, spread_y, spread_z = (int(size) + 1 for size in points.max(axis=0))
    keys = (points[:, 0] * spread_y + points[:, 1]) * spread_z + points[:, 2]
    _, first, index = np.unique(keys, return_index=True, return_inverse=True)
    return points[first] / 1000, index.reshape(-1, 3)
