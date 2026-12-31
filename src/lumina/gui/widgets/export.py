from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget
from stl import mesh

from lumina import save_color_3mf, save_mesh
from lumina.core.mesh_file import MESH_SUFFIXES
from lumina.utils.common_utils import format_bytes

FILTERS = "STL Files (*.stl);;3MF Files (*.3mf)"
COLOR_FILTER = "3MF Files (*.3mf)"


def confirm_large_file(parent: QWidget, size: int) -> bool:
    answer = QMessageBox.question(
        parent,
        "Very large file",
        f"This makes an STL of about {format_bytes(size)} and needs about "
        f"{format_bytes(size * 7)} of memory. A lower resolution makes it "
        "smaller.\n\nContinue?",
    )
    return answer == QMessageBox.Yes


def export_mesh(
    parent: QWidget, mesh_obj: mesh.Mesh | dict[str, mesh.Mesh], title: str, name: str
) -> bool:
    """Asks for a file and saves the mesh there. Returns False if nothing was saved.

    The parts of a color lithophane are saved together, which only 3MF can do.
    """
    in_color = isinstance(mesh_obj, dict)
    suffixes = [".3mf"] if in_color else MESH_SUFFIXES
    path, chosen = QFileDialog.getSaveFileName(
        parent,
        title,
        name + suffixes[0],
        COLOR_FILTER if in_color else FILTERS,
    )
    if not path:
        return False
    if Path(path).suffix.lower() not in suffixes:
        path += ".3mf" if in_color or "3mf" in chosen else ".stl"
    try:
        save = save_color_3mf if in_color else save_mesh
        save(mesh_obj, path)
    except OSError as e:
        QMessageBox.critical(parent, title, f"The file could not be saved.\n\n{e}")
        return False
    return True
