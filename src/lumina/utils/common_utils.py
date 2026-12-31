import os
import uuid


def generate_uuid_filename(path: str, extension: str) -> str:
    file_name = f"{uuid.uuid4()}.{extension.lstrip('.')}"
    return os.path.join(path, file_name)


def format_bytes(size_bytes: int) -> str:
    """Formats bytes into human readable binary units."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    if size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"
