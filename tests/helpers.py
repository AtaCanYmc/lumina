import zipfile
from xml.etree import ElementTree

import numpy as np
from stl import mesh as stl_mesh


def is_closed(mesh) -> bool:
    """True if every edge is shared by triangles that run along it in both directions."""
    points = np.round(mesh.vectors.reshape(-1, 3).astype(float), 3)
    _, index = np.unique(points, axis=0, return_inverse=True)
    faces = index.reshape(-1, 3)
    if any((faces[:, i] == faces[:, i - 1]).any() for i in range(3)):
        return False
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    count = index.max() + 1
    forward = np.sort(edges[:, 0] * count + edges[:, 1])
    backward = np.sort(edges[:, 1] * count + edges[:, 0])
    return np.array_equal(forward, backward)


def is_manifold(mesh) -> bool:
    """True if the mesh is closed and every edge belongs to exactly two triangles."""
    points = np.round(mesh.vectors.reshape(-1, 3).astype(float), 3)
    _, index = np.unique(points, axis=0, return_inverse=True)
    faces = index.reshape(-1, 3)
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    _, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    return is_closed(mesh) and bool((counts == 2).all())


def volume(mesh) -> float:
    return float(mesh.get_mass_properties()[0])


def read_3mf(path):
    """Reads the mesh of a 3MF file. Returns it with the unit the file states."""
    with zipfile.ZipFile(path) as package:
        assert package.testzip() is None
        root = ElementTree.fromstring(package.read("3D/3dmodel.model"))
    core = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
    points = np.array(
        [[float(v.get(axis)) for axis in "xyz"] for v in root.iter(f"{core}vertex")]
    )
    faces = np.array(
        [
            [int(t.get(corner)) for corner in ("v1", "v2", "v3")]
            for t in root.iter(f"{core}triangle")
        ]
    )
    result = stl_mesh.Mesh(np.zeros(len(faces), dtype=stl_mesh.Mesh.dtype))
    result.vectors[:] = points[faces]
    return result, root.get("unit")
