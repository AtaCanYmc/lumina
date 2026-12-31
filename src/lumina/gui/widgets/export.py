from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget
from stl import mesh

from lumina import save_mesh
from lumina.core.mesh_file import MESH_SUFFIXES

FILTERS = "STL Files (*.stl);;3MF Files (*.3mf)"


def export_mesh(parent: QWidget, mesh_obj: mesh.Mesh, title: str, name: str) -> bool:
    """Asks for a file and saves the mesh there. Returns False if nothing was saved."""
    path, chosen = QFileDialog.getSaveFileName(parent, title, f"{name}.stl", FILTERS)
    if not path:
        return False
    if Path(path).suffix.lower() not in MESH_SUFFIXES:
        path += ".3mf" if "3mf" in chosen else ".stl"
    try:
        save_mesh(mesh_obj, path)
    except OSError as e:
        QMessageBox.critical(parent, title, f"The file could not be saved.\n\n{e}")
        return False
    return True
