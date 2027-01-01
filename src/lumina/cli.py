import os
import sys
import tempfile
import time

import click

from lumina import (
    __version__,
    color_lithophane,
    color_test_tile,
    curved_lithophane,
    filament_test_tile,
    flat_lithophane,
    generate_spiral_betty_png,
    get_mesh_stats,
    measure_absorption,
    measure_color_absorption,
    nightlight_mount,
    open_viewer,
    save_color_3mf,
    save_mesh,
    slice_model,
    tealight_base,
)
from lumina.core.batch_service import (
    batch_targets,
    find_photos,
    largest_stl_bytes,
    run_batch,
)
from lumina.core.caption_service import DEFAULT_CAPTION_MM
from lumina.core.color_service import (
    BASE_MM,
    COLOR_ABSORPTION_PER_MM,
    expected_color_bytes,
    render_color,
)
from lumina.core.image_service import write_image
from lumina.core.mesh_file import MESH_SUFFIXES
from lumina.core.preview_service import ABSORPTION_PER_MM, render_backlit
from lumina.core.slicer_service import DEFAULT_FILAMENT, PRINTERS
from lumina.core.stl_service import LARGE_STL_BYTES, expected_stl_bytes
from lumina.utils.common_utils import format_bytes

BANNER = """
  __                     _
 / /   __  ______ ___  (_)___  ____ _
/ /   / / / / __ `__ \\/ / __ \\/ __ `/
/ /___/ /_/ / / / / / / / / / / /_/ /
/_____/\\__,_/_/ /_/ /_/_/_/ /_/\\__,_/
"""


def format_duration(seconds: float) -> str:
    """Formats seconds into readable string."""
    if seconds < 1.0:
        return f"{seconds * 1000:.0f} ms"
    return f"{seconds:.2f} s"


def render_box(title: str, rows: list[tuple[str, str]]) -> str:
    """Renders a clean unicode terminal box with key-value pairs."""
    key_col_width = max(len(k) for k, _ in rows) + 1
    val_col_width = max(len(v) for _, v in rows)
    inner_width = max(key_col_width + val_col_width + 2, len(title) + 6, 48)

    top_title = f"─ {title} "
    top_border = f"┌{top_title}" + "─" * (inner_width - len(top_title)) + "┐"
    bottom_border = "└" + "─" * inner_width + "┘"

    lines = [click.style(top_border, fg="cyan")]
    for k, v in rows:
        k_str = f"{k}:"
        line_content = f" {k_str.ljust(key_col_width + 1)}{v}"
        pad = " " * (inner_width - len(line_content))
        lines.append(
            click.style("│", fg="cyan")
            + click.style(f" {k_str.ljust(key_col_width + 1)}", dim=True)
            + click.style(v, bold=True)
            + pad
            + click.style("│", fg="cyan")
        )
    lines.append(click.style(bottom_border, fg="cyan"))
    return "\n".join(lines)


def print_banner() -> None:
    """Prints Lumina brand ASCII header."""
    click.secho(BANNER, fg="cyan", bold=True)
    click.secho(
        f" Lithophane & Vector Art 3D Generator  •  v{__version__}\n",
        fg="bright_black",
    )


@click.group(invoke_without_command=True)
@click.version_option(__version__, "-v", "--version", prog_name="lumina")
@click.pass_context
def cli(ctx: click.Context):
    """Lumina: Lithophane & Spiral Betty 3D STL generator.

    Transform photographs into 3D-printable lithophane STLs and spiral vector art.
    """
    if ctx.invoked_subcommand is None:
        print_banner()
        click.echo(ctx.get_help())


def photo_options(command):
    """Adds the size, crop and tone options, which color lithophanes have too."""
    options = [
        click.option(
            "--width",
            "-w",
            type=float,
            default=None,
            help="Width in mm. Leave out to match the photo's proportions.",
        ),
        click.option(
            "--height",
            "-h",
            type=float,
            default=None,
            help="Height in mm. Leave out to match the photo's proportions.",
        ),
        click.option(
            "--crop/--no-crop",
            default=False,
            help="With both dimensions set, crop the photo instead of stretching it.",
        ),
        click.option(
            "--crop-x",
            type=click.FloatRange(0, 1),
            default=0.5,
            help="With --crop, the part to keep of a wide photo: 0 is left, 1 is right.",
        ),
        click.option(
            "--crop-y",
            type=click.FloatRange(0, 1),
            default=0.5,
            help="With --crop, the part to keep of a tall photo: 0 is top, 1 is bottom.",
        ),
        click.option(
            "--mirror/--no-mirror",
            default=False,
            help="Mirror the image, to view the lithophane from its other side.",
        ),
        click.option(
            "--resolution", "-r", default=5, help="Resolution in pixels per mm."
        ),
        click.option(
            "--brightness",
            type=click.FloatRange(-100, 100),
            default=0.0,
            help="Make the photo brighter or darker, from -100 to 100.",
        ),
        click.option(
            "--contrast",
            type=click.FloatRange(-100, 100),
            default=0.0,
            help="Raise or lower the contrast, from -100 to 100.",
        ),
    ]
    for option in reversed(options):
        command = option(command)
    return command


def shared_options(command):
    """Adds the photo, thickness and frame options common to every lithophane command."""
    options = [
        click.option(
            "--max-thick",
            default=3.0,
            help="Maximum thickness (for dark areas) in mm.",
        ),
        click.option(
            "--min-thick",
            default=0.5,
            help="Minimum thickness (for light areas) in mm.",
        ),
        click.option(
            "--frame-thick",
            default=1.0,
            help="Width of the frame border in mm.",
        ),
        click.option(
            "--frame-height",
            default=2.0,
            help="Height of the frame border in mm (0 to auto-match max height).",
        ),
        click.option(
            "--enhance/--no-enhance",
            default=False,
            help="Enhance image contrast before processing.",
        ),
        click.option(
            "--normalize/--no-normalize",
            default=False,
            help="Normalize image before processing.",
        ),
        click.option(
            "--absorption",
            type=float,
            default=None,
            help="How strongly the filament dims light per mm, so the lit tones match "
            "the photo. Measure it with test-tile and read-tile.",
        ),
        click.option(
            "--caption",
            default=None,
            help="One line of text below the photo. Not for circles, hearts and outlines.",
        ),
        click.option(
            "--caption-height",
            type=float,
            default=DEFAULT_CAPTION_MM,
            help="Height of the caption in mm.",
        ),
    ]
    for option in reversed(options):
        command = option(command)
    return photo_options(command)


output_option = click.option(
    "--output",
    "-o",
    default=None,
    help="Output file, .stl or .3mf. Defaults to the input name with .stl.",
)


def flat_options(command):
    """Adds the options that only flat lithophanes have."""
    options = [
        click.option(
            "--shape",
            type=click.Choice(["rect", "circle", "heart"]),
            default="rect",
            help="Shape of the lithophane.",
        ),
        click.option(
            "--outline",
            type=click.Path(exists=True, dir_okay=False),
            default=None,
            help="Picture to use as the shape: black on a white or transparent "
            "background. The photo is cropped to fill it.",
        ),
        click.option(
            "--loop",
            type=click.FloatRange(min=0),
            default=0.0,
            help="Add a loop on top to hang it from, with a hole of this diameter in mm.",
        ),
    ]
    for option in reversed(options):
        command = option(command)
    return command


preview_option = click.option(
    "--preview",
    "-p",
    is_flag=True,
    default=False,
    help="Launch 3D WebGL viewport in browser upon completion.",
)
yes_option = click.option(
    "--yes",
    "-y",
    is_flag=True,
    default=False,
    help="Make very large files without asking.",
)


def is_interactive() -> bool:
    return sys.stdin.isatty()


def confirm_large_file(size: int, yes: bool) -> None:
    """Warns about a very large STL. Asks first when someone is there to answer."""
    if size <= LARGE_STL_BYTES:
        return
    click.secho(
        f"This makes a very large STL of about {format_bytes(size)} and needs about "
        f"{format_bytes(size * 7)} of memory. A lower --resolution makes it smaller.",
        fg="yellow",
        err=True,
    )
    if not yes and is_interactive():
        click.confirm("Continue?", abort=True)


def generate_stl(
    label: str,
    build,
    input_path: str,
    output: str | None,
    shape_rows: list[tuple[str, str]],
    preview: bool,
    yes: bool,
    settings: dict,
) -> None:
    """Builds a lithophane, saves it and prints a summary."""
    start_time = time.perf_counter()
    click.secho(f"Processing {input_path}...", fg="cyan")

    try:
        if output is None:
            output = f"{os.path.splitext(input_path)[0]}.stl"
        file_type = "3MF" if output.lower().endswith(".3mf") else "STL"

        expected = expected_stl_bytes(input_path, settings)
        size_text = format_bytes(expected)
        if file_type == "3MF":
            size_text = f"{format_bytes(expected // 4)} ({size_text} as STL)"
        click.secho(f"→ Expected file size: {size_text}", dim=True)
        confirm_large_file(expected, yes)

        click.secho(f"→ [1/3] Reading image and building mesh ({label})...", dim=True)
        mesh_obj = build(image_path=input_path, **settings)

        click.secho("→ [2/3] Lithophane mesh computation complete.", dim=True)

        click.secho(f"→ [3/3] Saving {file_type} to {output}...", dim=True)
        save_mesh(mesh_obj, output)

        elapsed = time.perf_counter() - start_time
        stats = get_mesh_stats(mesh_obj)
        size = f"{stats['width_mm']:.1f} × {stats['height_mm']:.1f}"
        if build is curved_lithophane:
            size += f" × {stats['depth_mm']:.1f}"

        click.secho(f"\nSuccess! {file_type} saved to: {output}", fg="green", bold=True)
        summary_rows = [
            ("Output File", os.path.abspath(output)),
            ("Dimensions", f"{size} mm"),
            (
                "Thickness",
                f"{settings['min_thickness']:.2f} mm (min) .. "
                f"{settings['max_thickness']:.2f} mm (max)",
            ),
            (
                "Frame",
                f"{settings['frame_thick_mm']:.1f} mm width, "
                f"{settings['frame_height_mm']:.1f} mm height",
            ),
            *shape_rows,
            ("Resolution", f"{settings['resolution']} px/mm"),
            ("Triangles", f"{stats['facets']:,} facets"),
            ("Est. Weight", f"{stats['weight_grams']} g (PLA)"),
            ("File Size", format_bytes(os.path.getsize(output))),
            ("Time Elapsed", format_duration(elapsed)),
        ]
        click.echo(render_box("Lumina Lithophane Summary", summary_rows))

        if preview:
            click.secho("\nLaunching 3D interactive viewport in browser...", fg="cyan")
            if file_type == "STL":
                open_viewer(output)
            else:
                # The viewer reads STL only.
                with tempfile.TemporaryDirectory() as folder:
                    name = os.path.splitext(os.path.basename(output))[0]
                    copy = os.path.join(folder, f"{name}.stl")
                    mesh_obj.save(copy)
                    open_viewer(copy)

    except click.Abort:
        raise
    except Exception as e:
        raise click.ClickException(str(e)) from e


def lithophane_settings(
    width,
    height,
    crop,
    crop_x,
    crop_y,
    mirror,
    max_thick,
    min_thick,
    frame_thick,
    frame_height,
    resolution,
    enhance,
    normalize,
    brightness,
    contrast,
    absorption,
    caption,
    caption_height,
) -> dict:
    """Maps the values of shared_options to the Python API's argument names."""
    return {
        "width_mm": width,
        "height_mm": height,
        "crop": crop,
        "crop_x": crop_x,
        "crop_y": crop_y,
        "mirror": mirror,
        "max_thickness": max_thick,
        "min_thickness": min_thick,
        "frame_thick_mm": frame_thick,
        "frame_height_mm": frame_height,
        "resolution": resolution,
        "enhance": enhance,
        "normalize": normalize,
        "brightness": brightness,
        "contrast": contrast,
        "absorption_per_mm": absorption,
        "caption": caption,
        "caption_height_mm": caption_height,
    }


def flat_settings(shape, outline, loop, **options) -> dict:
    """Maps the values of shared_options and flat_options to API argument names."""
    return {
        **lithophane_settings(**options),
        "shape": shape,
        "outline_path": outline,
        "loop_mm": loop,
    }


@cli.command()
@click.argument("input_path", type=click.Path(exists=True))
@output_option
@shared_options
@flat_options
@preview_option
@yes_option
def flat(
    input_path: str,
    output: str | None,
    preview: bool,
    yes: bool,
    **options,
):
    """Generates a flat lithophane STL from an image.

    The photo keeps its proportions unless both --width and --height are set.
    With neither, the result fits within 100 x 150 mm.

    The image reads correctly from the flat side. Add --mirror to view it from
    the relief side.

    INPUT_PATH: Path to the source image file.
    """
    label = "custom outline" if options["outline"] else options["shape"]
    generate_stl(
        label=label,
        build=flat_lithophane,
        input_path=input_path,
        output=output,
        shape_rows=[("Shape", label)],
        preview=preview,
        yes=yes,
        settings=flat_settings(**options),
    )


@cli.command()
@click.argument("input_path", type=click.Path(exists=True))
@output_option
@shared_options
@click.option(
    "--angle",
    "-a",
    type=click.FloatRange(10, 360),
    default=120.0,
    show_default=True,
    help="Arc in degrees. 360 makes a closed cylinder.",
)
@click.option(
    "--diameter",
    "-d",
    type=float,
    default=None,
    help="Inner diameter in mm. Use it instead of --width.",
)
@preview_option
@yes_option
def curved(
    input_path: str,
    output: str | None,
    angle: float,
    diameter: float | None,
    preview: bool,
    yes: bool,
    **options,
):
    """Generates a curved panel or a cylinder lampshade from an image.

    The relief is on the outside and the image reads correctly from there. The
    width is measured along the smooth inner wall. The STL stands upright, ready
    to print.

    INPUT_PATH: Path to the source image file.
    """
    generate_stl(
        label="cylinder" if angle == 360 else f"{angle:g}° arc",
        build=curved_lithophane,
        input_path=input_path,
        output=output,
        shape_rows=[("Shape", "cylinder" if angle == 360 else f"{angle:g}° arc")],
        preview=preview,
        yes=yes,
        settings={
            **lithophane_settings(**options),
            "angle": angle,
            "diameter_mm": diameter,
        },
    )


@cli.command(short_help="Turn a folder of photos into flat lithophanes.")
@click.argument("input_dir", type=click.Path(exists=True, file_okay=False))
@click.option(
    "--output",
    "-o",
    default=None,
    help="Folder for the models. Defaults to the input folder.",
)
@click.option(
    "--format",
    "file_format",
    type=click.Choice([suffix[1:] for suffix in MESH_SUFFIXES]),
    default="stl",
    help="File format of the models.",
)
@shared_options
@flat_options
@yes_option
def batch(
    input_dir: str,
    output: str | None,
    file_format: str,
    yes: bool,
    **options,
):
    """Turns every photo in a folder into a flat lithophane.

    Reads JPG, PNG, WebP, BMP and TIFF files, and HEIC with the heic extra.

    All photos share the same settings. A photo that fails does not stop the
    others, but the command then exits with an error. Subfolders are skipped.

    INPUT_DIR: Folder with the source photos.
    """
    photos = find_photos(input_dir)
    if not photos:
        raise click.ClickException(f"No photos found in {input_dir}")

    settings = flat_settings(**options)
    targets = batch_targets(photos, output or input_dir, f".{file_format}")
    confirm_large_file(largest_stl_bytes(photos, settings), yes)
    failed = 0
    results = run_batch(flat_lithophane, photos, targets, settings)
    for number, (photo, target, error) in enumerate(
        zip(photos, targets, results), start=1
    ):
        progress = f"[{number}/{len(photos)}] {photo.name}"
        if error:
            failed += 1
            click.secho(f"{progress}: {error}", fg="red", err=True)
        else:
            click.echo(f"{progress} → {target} ({format_bytes(target.stat().st_size)})")

    if failed:
        raise click.ClickException(f"{failed} of {len(photos)} photos failed.")
    click.secho(
        f"\nSuccess! {len(photos)} {file_format.upper()} files saved.",
        fg="green",
        bold=True,
    )


tolerance_option = click.option(
    "--tolerance",
    "-t",
    default=0.3,
    show_default=True,
    help="Gap on each side in mm. Raise it if the parts fit too tightly.",
)


def generate_part(build, output: str, **settings) -> None:
    """Builds an accessory, saves it and prints its size."""
    try:
        mesh_obj = build(**settings)
        save_mesh(mesh_obj, output)
    except Exception as e:
        raise click.ClickException(str(e)) from e
    stats = get_mesh_stats(mesh_obj)
    click.secho(f"Success! Saved to: {output}", fg="green", bold=True)
    click.echo(
        f"{stats['width_mm']:.1f} × {stats['height_mm']:.1f} × "
        f"{stats['depth_mm']:.1f} mm, {stats['weight_grams']} g (PLA)"
    )


@cli.command(short_help="Tea-light base for a cylinder lampshade.")
@click.option(
    "--diameter",
    "-d",
    type=float,
    required=True,
    help="Inner diameter of the cylinder in mm.",
)
@click.option(
    "--light-diameter",
    default=38.0,
    show_default=True,
    help="Diameter of the LED tea light in mm.",
)
@tolerance_option
@click.option("--output", "-o", default="tealight_base.stl", show_default=True)
def base(diameter: float, light_diameter: float, tolerance: float, output: str):
    """Generates a base that holds an LED tea light inside a cylinder.

    Use the same --diameter as for "lumina curved --angle 360". Use LED lights
    only: a flame or a hot bulb melts PLA.
    """
    generate_part(
        tealight_base,
        output,
        shade_diameter_mm=diameter,
        light_diameter_mm=light_diameter,
        tolerance_mm=tolerance,
    )


@cli.command(short_help="Clip that holds a flat panel in front of a nightlight.")
@click.option(
    "--socket-diameter",
    "-d",
    type=float,
    required=True,
    help="Outer diameter of the nightlight's round lamp holder in mm.",
)
@click.option(
    "--panel-thickness",
    default=5.0,
    show_default=True,
    help="Thickness of the panel at its bottom edge in mm, frame included.",
)
@click.option(
    "--width",
    "-w",
    default=40.0,
    show_default=True,
    help="Width of the slot in mm.",
)
@tolerance_option
@click.option("--output", "-o", default="nightlight_mount.stl", show_default=True)
def mount(
    socket_diameter: float,
    panel_thickness: float,
    width: float,
    tolerance: float,
    output: str,
):
    """Generates a clip that holds a flat panel in front of a nightlight.

    Nightlights differ, so measure the lamp holder first. Use LED lights only: a
    hot bulb melts PLA.
    """
    generate_part(
        nightlight_mount,
        output,
        socket_diameter_mm=socket_diameter,
        panel_thickness_mm=panel_thickness,
        width_mm=width,
        tolerance_mm=tolerance,
    )


def tile_options(command):
    """Adds the layers of the color stack, which the tile and the photo share."""
    options = [
        click.option(
            "--color-layers",
            type=click.IntRange(1, 20),
            default=5,
            show_default=True,
            help="Most layers of each color.",
        ),
        click.option(
            "--layer-height",
            type=click.FloatRange(0.04, 0.4),
            default=0.12,
            show_default=True,
            help="Layer height you print with, in mm. The first layer must be 0.2 mm.",
        ),
    ]
    for option in reversed(options):
        command = option(command)
    return command


@cli.command("color", short_help="Color lithophane for multi-color printers.")
@click.argument("input_path", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "--output",
    "-o",
    default=None,
    help="Output .3mf file. Defaults to the input name with _color.3mf.",
)
@photo_options
@click.option(
    "--max-thick",
    default=2.4,
    show_default=True,
    help="Largest thickness of the white relief in mm, on top of the color layers.",
)
@click.option(
    "--min-thick",
    default=0.4,
    show_default=True,
    help="Smallest thickness of the white relief in mm.",
)
@click.option(
    "--frame-thick",
    default=2.0,
    show_default=True,
    help="Width of the white frame in mm.",
)
@click.option(
    "--absorption",
    type=float,
    default=ABSORPTION_PER_MM,
    show_default=True,
    help="How strongly the white filament dims light per mm.",
)
@click.option(
    "--color-absorption",
    type=float,
    nargs=3,
    default=(COLOR_ABSORPTION_PER_MM,) * 3,
    show_default=True,
    metavar="CYAN MAGENTA YELLOW",
    help="How much more each colored filament dims light than white, per mm. Measure it with "
    "color-tile and read-color-tile.",
)
@tile_options
@click.option(
    "--picture",
    type=click.Path(dir_okay=False),
    default=None,
    help="Also save a PNG of the simulated result, lit from behind.",
)
@yes_option
def color(
    input_path: str,
    output: str | None,
    max_thick: float,
    min_thick: float,
    frame_thick: float,
    absorption: float,
    color_absorption: tuple[float, float, float],
    color_layers: int,
    layer_height: float,
    picture: str | None,
    yes: bool,
    **options,
):
    """Turns a photo into a color lithophane of white, cyan, magenta and yellow.

    For printers that change filament by themselves. Print it lying flat with a
    first layer of 0.2 mm, the other layers at --layer-height and 100% infill. The
    filament slots are 1 white, 2 yellow, 3 magenta and 4 cyan.

    INPUT_PATH: Path to the source image file.
    """
    settings = {
        "width_mm": options.pop("width"),
        "height_mm": options.pop("height"),
        "max_thickness": max_thick,
        "min_thickness": min_thick,
        "frame_thick_mm": frame_thick,
        "absorption_per_mm": absorption,
        "color_absorption": color_absorption,
        "color_layers": color_layers,
        "layer_mm": layer_height,
        **options,
    }
    if output is None:
        output = f"{os.path.splitext(input_path)[0]}_color.3mf"
    start_time = time.perf_counter()
    click.secho(f"Processing {input_path}...", fg="cyan")
    try:
        if picture is not None:
            drawing = {k: v for k, v in settings.items() if k != "resolution"}
            os.makedirs(os.path.dirname(os.path.abspath(picture)), exist_ok=True)
            write_image(picture, render_color(input_path, **drawing))
            click.secho(f"Picture saved to: {picture}", fg="green")
        confirm_large_file(expected_color_bytes(input_path, settings), yes)
        parts = color_lithophane(input_path, **settings)
        save_color_3mf(parts, output)
    except click.Abort:
        raise
    except Exception as e:
        raise click.ClickException(str(e)) from e
    width, height, depth = parts["relief"].vectors.max(axis=(0, 1))
    click.secho(f"\nSuccess! 3MF saved to: {output}", fg="green", bold=True)
    rows = [
        ("Output File", os.path.abspath(output)),
        ("Dimensions", f"{width:.1f} × {height:.1f} × {depth:.1f} mm"),
        ("Filaments", ", ".join(name for name in parts if name != "relief")),
        ("Layer Height", f"{layer_height:g} mm, first layer {BASE_MM:g} mm"),
        ("Triangles", f"{sum(len(part) for part in parts.values()):,} facets"),
        ("File Size", format_bytes(os.path.getsize(output))),
        ("Time Elapsed", format_duration(time.perf_counter() - start_time)),
    ]
    click.echo(render_box("Lumina Color Lithophane Summary", rows))


@cli.command("color-tile", short_help="Test chart to measure colored filaments with.")
@click.option("--output", "-o", default="color_tile.3mf", show_default=True)
@tile_options
def color_tile(output: str, color_layers: int, layer_height: float):
    """Generates a chart with 0 to 5 layers of cyan, magenta and yellow.

    Print it lying flat, with the filaments and settings of your color lithophanes.
    Light it from behind, take a photo of the smooth side and run "lumina
    read-color-tile".
    """
    try:
        save_color_3mf(color_test_tile(color_layers, layer_height), output)
    except (OSError, ValueError) as e:
        raise click.ClickException(str(e)) from e
    click.secho(f"3MF saved to: {output}", fg="green", bold=True)


@cli.command(
    "read-color-tile", short_help="Measure colored filaments from a photo of the chart."
)
@click.argument("photo_path", type=click.Path(exists=True, dir_okay=False))
@tile_options
def read_color_tile(photo_path: str, color_layers: int, layer_height: float):
    """Measures cyan, magenta and yellow filament, for the --color-absorption option.

    Crop the photo to the edges of the chart, with cyan at the top and the clear
    fields on the left. Use the layer options that the chart was made with. The
    result is an estimate, because phones adjust photos.

    PHOTO_PATH: Photo of the printed chart, lit evenly from behind.
    """
    try:
        measured = measure_color_absorption(photo_path, color_layers, layer_height)
    except (OSError, ValueError) as e:
        raise click.ClickException(str(e)) from e
    values = " ".join(f"{value:g}" for value in measured)
    click.secho(f"Cyan, magenta, yellow: {values} per mm", fg="green", bold=True)
    click.echo(f"Add this to your color lithophanes: --color-absorption {values}")


@cli.command("test-tile", short_help="Test strip to measure a filament with.")
@click.option("--output", "-o", default="test_tile.stl", show_default=True)
def test_tile(output: str):
    """Generates a strip with steps from 0.5 to 4 mm thick.

    Print it upright with the settings of your lithophanes. Then hold it in front
    of an even light, take a photo and run "lumina read-tile".
    """
    generate_part(filament_test_tile, output)


@cli.command("read-tile", short_help="Measure a filament from a photo of the strip.")
@click.argument("photo_path", type=click.Path(exists=True, dir_okay=False))
def read_tile(photo_path: str):
    """Measures how strongly a filament dims light, for the --absorption option.

    Take the photo with the test tile lit evenly from behind, and crop it to the
    edges of the tile. The result is an estimate, because phones adjust photos.

    PHOTO_PATH: Photo of the printed test tile.
    """
    try:
        absorption = measure_absorption(photo_path)
    except (OSError, ValueError) as e:
        raise click.ClickException(str(e)) from e
    click.secho(f"Absorption: {absorption:g} per mm", fg="green", bold=True)
    click.echo(f"Add this to your lithophanes: --absorption {absorption:g}")


@cli.command("slice", short_help="Prepare a model for an Anycubic Kobra printer.")
@click.argument("model_path", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "--printer",
    type=click.Choice(list(PRINTERS)),
    required=True,
    help="Your printer, with a 0.4 mm nozzle.",
)
@click.option(
    "--filament",
    default=DEFAULT_FILAMENT,
    show_default=True,
    help="Name of a filament in the slicer's profiles for the printer.",
)
@click.option(
    "--upright/--as-exported",
    default=None,
    help="Stand the model on its bottom edge, or leave it as it is.  "
    "[default: upright for flat panels with a straight bottom edge]",
)
@click.option(
    "--slicer",
    "slicer_path",
    type=click.Path(exists=True),
    default=None,
    help="Path of Anycubic Slicer Next, if it is not found by itself.",
)
@click.option(
    "--output",
    "-o",
    default=None,
    help="Sliced project (default: <model>_<printer>.3mf).",
)
def slice_command(
    model_path: str,
    printer: str,
    filament: str,
    upright: bool | None,
    slicer_path: str | None,
    output: str | None,
):
    """Slices a lithophane or lamp part with the settings for lithophanes.

    Needs Anycubic Slicer Next on this computer. Open the result there, check it and
    start the print yourself. Nothing is sent to the printer.

    MODEL_PATH: STL or 3MF model made by Lumina.
    """
    output = output or f"{os.path.splitext(model_path)[0]}_{printer}.3mf"
    click.secho(f"Slicing {model_path} for the {PRINTERS[printer]}...", fg="cyan")
    try:
        result = slice_model(
            model_path, printer, output, filament, upright, slicer_path
        )
    except (OSError, ValueError, RuntimeError) as e:
        raise click.ClickException(str(e)) from e
    click.secho(f"Success! Sliced project saved to: {output}", fg="green", bold=True)
    size = " × ".join(f"{side:.1f}" for side in result["size_mm"])
    rows = [
        ("Printer", result["printer"]),
        ("Filament", result["filament"]),
        ("Position", "Stood upright" if result["upright"] else "As exported"),
        ("Size on Bed", f"{size} mm"),
        ("Layers", str(result["layers"] or "unknown")),
        ("Print Time", f"{result['print_time'] or 'unknown'} (estimate)"),
        ("Filament Used", f"{result['filament_grams'] or 'unknown'} g"),
    ]
    click.echo(render_box("Lumina Slice Summary", rows))
    click.echo(
        "Open it in Anycubic Slicer Next, check the preview and start the print."
    )


@cli.command(
    "view", short_help="Interactive 3D WebGL viewport and backlight simulation."
)
@click.argument("stl_path", type=click.Path(exists=True, dir_okay=False))
@click.option("--output", "-o", default=None, help="Save standalone HTML viewer file.")
@click.option(
    "--no-browser",
    is_flag=True,
    default=False,
    help="Do not open default browser automatically.",
)
def view(stl_path: str, output: str | None, no_browser: bool):
    """Interactive 3D WebGL viewport and physical backlight simulation.

    Inspect any 3D STL lithophane model, rotate/pan/zoom in 3D, toggle
    wireframe, solid, or simulated backlight translucency with adjustable
    color temperature.
    """
    try:
        html_path = open_viewer(
            stl_path=stl_path,
            output_html=output,
            open_browser=not no_browser,
        )
        click.secho(f"3D Viewport HTML ready at: {html_path}", fg="green", bold=True)
    except Exception as e:
        raise click.ClickException(str(e)) from e


@cli.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.option("--output", "-o", default=None, help="Output PNG file path.")
@click.option("--radius", "-r", default=100.0, help="Radius in mm.")
@click.option("--resolution", default=5, help="Resolution in pixels per mm.")
@click.option("--lines", default=30, help="Number of spiral lines.")
@click.option("--angle-step", default=0.05, help="Angle step for spiral.")
def spiral(
    input_path: str,
    output: str | None,
    radius: float,
    resolution: int,
    lines: int,
    angle_step: float,
):
    """Generates a spiral betty art image."""
    start_time = time.perf_counter()
    try:
        click.secho(f"Processing {input_path}...", fg="cyan")
        click.secho(
            f"→ [1/2] Computing spiral betty lines (radius={radius:.1f} mm, lines={lines})...",
            dim=True,
        )

        result = generate_spiral_betty_png(
            image_path=input_path,
            radius_mm=radius,
            resolution=resolution,
            lines=lines,
            angle_step=angle_step,
        )

        if output is None:
            base, _ = os.path.splitext(input_path)
            output = f"{base}_spiral.png"

        output_dir = os.path.dirname(os.path.abspath(output))
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        click.secho(f"→ [2/2] Saving image to {output}...", dim=True)
        write_image(output, result)

        elapsed = time.perf_counter() - start_time
        file_size = os.path.getsize(output) if os.path.exists(output) else 0
        h, w = result.shape[:2]

        click.secho(f"\nSuccess! Spiral art saved to: {output}", fg="green", bold=True)
        summary_rows = [
            ("Output File", os.path.abspath(output)),
            ("Image Size", f"{w} × {h} px"),
            ("Target Radius", f"{radius:.1f} mm"),
            ("Spiral Lines", str(lines)),
            ("Angle Step", f"{angle_step}"),
            ("Resolution", f"{resolution} px/mm"),
            ("File Size", format_bytes(file_size)),
            ("Time Elapsed", format_duration(elapsed)),
        ]
        click.echo(render_box("Lumina Spiral Summary", summary_rows))

    except Exception as e:
        raise click.ClickException(str(e)) from e


@cli.command("interactive", short_help="Interactive guided wizard for Lumina.")
@click.pass_context
def interactive(ctx: click.Context):
    """Guided step-by-step wizard for Lumina."""
    print_banner()
    click.secho("Interactive Wizard\n", fg="cyan", bold=True)
    click.echo("Select generation mode:")
    click.echo("  [1] Flat Lithophane  (3D printable STL mesh)")
    click.echo("  [2] Spiral Betty Art (2D continuous line spiral PNG)")
    mode = click.prompt("Mode", type=click.Choice(["1", "2"]), default="1")

    image_path = click.prompt(
        "Source image path",
        type=click.Path(exists=True, dir_okay=False, readable=True),
    )

    if mode == "1":
        click.secho("\n─── Lithophane Geometry ───", dim=True)
        width = click.prompt("Width (mm)", type=float, default=100.0)
        height = click.prompt(
            "Height (mm, 0 to match the photo)", type=float, default=0.0
        )
        shape = click.prompt(
            "Shape",
            type=click.Choice(["rect", "circle", "heart"]),
            default="rect",
        )
        resolution = click.prompt("Resolution (px/mm)", type=int, default=5)
        max_thick = click.prompt("Max thickness (mm)", type=float, default=3.0)
        min_thick = click.prompt("Min thickness (mm)", type=float, default=0.5)
        frame_thick = click.prompt(
            "Frame border thickness (mm)", type=float, default=1.0
        )
        frame_height = click.prompt("Frame border height (mm)", type=float, default=2.0)
        enhance = click.confirm("Enhance image contrast?", default=False)
        normalize = click.confirm("Normalize image?", default=False)

        base, _ = os.path.splitext(image_path)
        suggested_out = f"{base}.stl"
        output = click.prompt("Output STL path", default=suggested_out)

        click.echo("")
        if not click.confirm("Start generation with these settings?", default=True):
            click.secho("Cancelled.", fg="yellow")
            return

        ctx.invoke(
            flat,
            input_path=image_path,
            output=output,
            width=width,
            height=height or None,
            crop=False,
            mirror=False,
            max_thick=max_thick,
            min_thick=min_thick,
            frame_thick=frame_thick,
            frame_height=frame_height,
            resolution=resolution,
            shape=shape,
            enhance=enhance,
            normalize=normalize,
            preview=False,
        )
    else:
        click.secho("\n─── Spiral Art Settings ───", dim=True)
        radius = click.prompt("Radius (mm)", type=float, default=100.0)
        lines = click.prompt("Spiral lines count", type=int, default=30)
        resolution = click.prompt("Resolution (px/mm)", type=int, default=5)
        angle_step = click.prompt("Angle step", type=float, default=0.05)

        base, _ = os.path.splitext(image_path)
        suggested_out = f"{base}_spiral.png"
        output = click.prompt("Output PNG path", default=suggested_out)

        click.echo("")
        if not click.confirm("Start generation with these settings?", default=True):
            click.secho("Cancelled.", fg="yellow")
            return

        ctx.invoke(
            spiral,
            input_path=image_path,
            output=output,
            radius=radius,
            resolution=resolution,
            lines=lines,
            angle_step=angle_step,
        )


@cli.command("gui", short_help="Launch Lumina Studio desktop graphical application.")
def gui():
    """Launch Lumina Studio desktop graphical application.

    Provides a native GUI with drag-and-drop image import, dual tabs for
    Lithophane 3D STL generation and Spiral Betty art, and 3D viewport integration.
    """
    try:
        from lumina.gui.main import launch_gui
    except ImportError as e:
        raise click.ClickException(
            "PySide6 is required to launch the GUI. "
            'Install it using: pip install "lumina-tools[gui]" or pip install PySide6'
        ) from e

    launch_gui()


@cli.command("preview")
@click.argument("input_path", type=click.Path(exists=True))
@click.option(
    "--output",
    "-o",
    default=None,
    help="Output PNG path. Defaults to the input name with _preview.png.",
)
@shared_options
@flat_options
@click.option(
    "--angle",
    "-a",
    type=click.FloatRange(10, 360),
    default=None,
    help="Arc of a curved lithophane in degrees. 360 for a cylinder.",
)
@click.option(
    "--diameter",
    "-d",
    type=float,
    default=None,
    help="Inner diameter of a curved lithophane in mm.",
)
def preview_command(
    input_path: str,
    output: str | None,
    angle: float | None,
    diameter: float | None,
    **options,
):
    """Saves a picture of a lithophane lit from behind, without making an STL.

    Takes the options of flat and curved, so you can check them first. The light
    is simulated. Curved shapes are shown unrolled. The resolution and the frame
    height make no difference here.

    INPUT_PATH: Path to the source image file.
    """
    if diameter is not None and angle is None:
        angle = 120.0  # The default of the curved command
    settings = flat_settings(**options)
    flat_only = settings["shape"] != "rect" or settings["outline_path"]
    if angle is not None and (flat_only or settings["loop_mm"]):
        raise click.UsageError(
            "--shape, --outline and --loop cannot be combined with --angle or "
            "--diameter."
        )
    del settings["resolution"], settings["frame_height_mm"]
    if output is None:
        output = f"{os.path.splitext(input_path)[0]}_preview.png"
    try:
        picture = render_backlit(
            input_path, angle=angle, diameter_mm=diameter, **settings
        )
        os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
        write_image(output, picture)
    except Exception as e:
        raise click.ClickException(str(e)) from e
    click.secho(f"Preview saved to: {output}", fg="green")


@cli.command("mcp", short_help="Let AI agents make lithophanes, over MCP.")
@click.argument("folders", nargs=-1, type=click.Path(exists=True, file_okay=False))
def mcp_command(folders: tuple[str, ...]):
    """Runs an MCP server, so AI agents can use Lumina on this computer.

    An MCP client such as Claude starts this command itself and talks to it over
    standard input and output.

    FOLDERS: Folders the agent may read photos from and save files to. Defaults
    to the current folder.
    """
    try:
        from lumina.mcp_server import create_server
    except ImportError as e:
        raise click.ClickException(
            "The MCP server needs an extra package. "
            'Install it with: pip install "lumina-tools[mcp]"'
        ) from e

    try:
        server = create_server(folders or [os.getcwd()])
    except ValueError as e:
        raise click.ClickException(str(e)) from e
    server.run()


cli.add_command(interactive, name="wizard")
cli.add_command(gui, name="app")


if __name__ == "__main__":
    cli()


def main():
    """Console script entry point expected by pyproject: lumina.cli:main

    Keeps backward compatibility with the current `cli()` function.
    """
    cli()
