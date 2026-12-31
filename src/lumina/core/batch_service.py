from collections.abc import Callable, Iterator
from pathlib import Path

from stl import mesh

from .image_service import PHOTO_SUFFIXES
from .mesh_file import save_mesh
from .stl_service import expected_stl_bytes


def find_photos(folder: str | Path) -> list[Path]:
    """Lists the photos in a folder by name. Skips subfolders and hidden files."""
    return sorted(
        path
        for path in Path(folder).iterdir()
        if path.is_file()
        and path.suffix.lower() in PHOTO_SUFFIXES
        and not path.name.startswith(".")
    )


def batch_targets(photos: list[Path], folder: str | Path, suffix: str) -> list[Path]:
    """Picks a file for the model of each photo.

    photo.jpg and photo.png would both be saved as photo.stl, so they keep their
    full names. So does photo.jpg.png, whose stem is another photo's full name.
    """
    names = [path.name.lower() for path in photos]
    stems = [path.stem.lower() for path in photos]
    return [
        Path(folder)
        / f"{photo.name if stems.count(stem) > 1 or stem in names else photo.stem}{suffix}"
        for photo, stem in zip(photos, stems)
    ]


def largest_stl_bytes(photos: list[Path], settings: dict) -> int:
    """Estimates the largest STL of a batch. Unreadable photos are reported later."""
    if settings["width_mm"] is not None and settings["height_mm"] is not None:
        return expected_stl_bytes("", settings)
    sizes = [0]
    for photo in photos:
        try:
            sizes.append(expected_stl_bytes(str(photo), settings))
        except (OSError, ValueError):
            continue
    return max(sizes)


def run_batch(
    build: Callable[..., mesh.Mesh],
    photos: list[Path],
    targets: list[Path],
    settings: dict,
) -> Iterator[Exception | None]:
    """Makes and saves one model per step. Yields its error, or None if it worked.

    A photo that fails does not stop the others.
    """
    for photo, target in zip(photos, targets):
        try:
            save_mesh(build(image_path=str(photo), **settings), str(target))
        except Exception as e:
            yield e
        else:
            yield None
