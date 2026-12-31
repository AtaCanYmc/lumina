import numpy as np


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


def volume(mesh) -> float:
    return float(mesh.get_mass_properties()[0])
