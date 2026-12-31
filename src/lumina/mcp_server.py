"""MCP server that lets AI agents make lithophanes from photos on this computer.

Start it with `lumina mcp FOLDER`. It needs the optional `mcp` package, so only
the `mcp` command imports this module.
"""

import functools
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal

import cv2
import numpy as np
from mcp.server.mcpserver import Image, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field
from stl import mesh as stl_mesh

from lumina import (
    __version__,
    color_lithophane,
    curved_lithophane,
    flat_lithophane,
    generate_spiral_betty_png,
    get_mesh_stats,
    nightlight_mount,
    open_viewer,
    save_color_3mf,
    save_mesh,
    tealight_base,
)
from lumina.core.caption_service import DEFAULT_CAPTION_MM
from lumina.core.color_service import (
    BASE_MM,
    COLOR_ABSORPTION_PER_MM,
    expected_color_bytes,
    render_color,
)
from lumina.core.image_service import (
    PHOTO_SUFFIXES,
    fit_dimensions,
    read_image,
    write_image,
)
from lumina.core.mesh_file import MESH_SUFFIXES
from lumina.core.preview_service import ABSORPTION_PER_MM, render_backlit
from lumina.core.stl_service import LARGE_STL_BYTES, expected_stl_bytes

INSTRUCTIONS = """\
Lumina turns photos into lithophanes: thin 3D-printable reliefs that show the
picture when lit from behind. Dark areas become thick, light areas thin.

Usual order: inspect_photo, preview_lithophane to check the look with the user,
create_lithophane, then create_viewer_page if the user wants to turn the model
around in a browser. The viewer reads .stl files only.

- Paths are absolute, or relative to the first allowed folder.
- Sizes are in millimeters and include the frame. Give width or height and the
  other follows the photo. Give both only to crop or stretch.
- Print upright at 0.12 mm layers with 100% infill, in white PLA.
- Color lithophanes need a printer that changes between four filaments by itself.
  Ask before you make one. They print lying flat, with a first layer of 0.2 mm.
- Lamps: use LED lights only. A flame or a hot bulb melts PLA. Say so whenever
  you make a base, a clip or a lampshade.
- Existing files are kept unless overwrite is true. Ask the user first.
"""

READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
# Destructive because overwrite=true replaces a file.
WRITES_FILE = ToolAnnotations(
    read_only_hint=False, destructive_hint=True, open_world_hint=False
)

Shape = Literal["rect", "circle", "heart", "curved", "cylinder"]
PhotoPath = Annotated[str, Field(description="Path to the photo.")]
Width = Annotated[
    float | None,
    Field(
        description="Outer width in mm. On curved shapes, measured along the inner wall."
    ),
]
Height = Annotated[float | None, Field(description="Outer height in mm.")]
Crop = Annotated[
    bool,
    Field(
        description="With width and height set, crop the photo instead of stretching it."
    ),
]
Normalize = Annotated[
    bool,
    Field(
        description="Stretch a flat, grey photo over the full thickness range. "
        "Follow the advice of inspect_photo."
    ),
]
Enhance = Annotated[bool, Field(description="Raise the local contrast.")]
CropX = Annotated[
    float,
    Field(
        description="With crop, the part to keep of a wide photo. 0 is left, 1 is right.",
        ge=0,
        le=1,
    ),
]
CropY = Annotated[
    float,
    Field(
        description="With crop, the part to keep of a tall photo. 0 is top, 1 is bottom.",
        ge=0,
        le=1,
    ),
]
Brightness = Annotated[
    float, Field(description="Brighter above 0, darker below.", ge=-100, le=100)
]
Contrast = Annotated[
    float, Field(description="More contrast above 0, less below.", ge=-100, le=100)
]
Absorption = Annotated[
    float | None,
    Field(
        description="How strongly the filament dims light, so the lit tones match the "
        "photo. Only set a value the user measured with lumina read-tile.",
        gt=0,
    ),
]
Caption = Annotated[
    str | None,
    Field(
        description="One line of text below the photo, for rect, curved and cylinder. "
        "Only add one the user asked for."
    ),
]
CaptionHeight = Annotated[float, Field(description="Height of the caption in mm.")]
Outline = Annotated[
    str | None,
    Field(
        description="Path to a picture to use as the shape: black on a white or "
        "transparent background, in one piece. Leave shape at rect."
    ),
]
Loop = Annotated[
    float,
    Field(
        description="Adds a loop on top of a flat shape, with a hole of this diameter "
        "in mm. 4 suits string. 0 for no loop.",
        ge=0,
    ),
]
ModelPath = Annotated[
    str,
    Field(
        description="Where to save the model. Ends in .stl, or in .3mf for a file about 4 times smaller."
    ),
]
Mirror = Annotated[
    bool,
    Field(
        description="Mirror the image. Flat shapes read correctly from the smooth side "
        "and curved shapes from the outside, unless mirrored."
    ),
]
MinThickness = Annotated[float, Field(description="Thickness of white areas in mm.")]
MaxThickness = Annotated[float, Field(description="Thickness of black areas in mm.")]
FrameWidth = Annotated[
    float, Field(description="Frame width in mm. 0 for no frame.", ge=0)
]
Tolerance = Annotated[
    float, Field(description="Gap on each side in mm. Raise it if parts fit tightly.")
]
WhiteAbsorption = Annotated[
    float,
    Field(
        description="How strongly the white filament dims light per mm. Only change it "
        "to a value the user measured with lumina read-tile.",
        gt=0,
    ),
]
ColorAbsorption = Annotated[
    list[float] | None,
    Field(
        description="Three numbers for cyan, magenta and yellow filament. Only set "
        "values the user measured with lumina read-color-tile.",
        min_length=3,
        max_length=3,
    ),
]
ColorLayers = Annotated[
    int, Field(description="Most layers of each color.", ge=1, le=20)
]
LayerHeight = Annotated[
    float,
    Field(
        description="Layer height the user prints with, in mm. The first layer must be "
        "0.2 mm.",
        ge=0.04,
        le=0.4,
    ),
]
Overwrite = Annotated[
    bool, Field(description="Replace an existing file. Ask the user first.")
]


@dataclass
class PhotoReport:
    width_px: int
    height_px: int
    darkest: int
    brightest: int
    average_brightness: int
    default_width_mm: float
    default_height_mm: float
    advice: list[str]


@dataclass
class ModelReport:
    path: str
    width_mm: float
    height_mm: float
    depth_mm: float
    triangles: int
    file_size_mb: float
    pla_weight_grams: float


@dataclass
class ColorReport(ModelReport):
    filaments: list[str]
    first_layer_mm: float
    layer_height_mm: float


@dataclass
class FileReport:
    path: str


class Workspace:
    """Keeps every file the agent names inside the folders the user allowed."""

    def __init__(self, folders: Sequence[str | Path]):
        self.folders = [Path(folder).expanduser().resolve() for folder in folders]
        for folder in self.folders:
            if not folder.is_dir():
                raise ValueError(f"Not a folder: {folder}")
            if folder == Path(folder.anchor):
                raise ValueError(
                    "Refusing to give access to the whole disk. Name a folder, "
                    "for example: lumina mcp ~/Pictures"
                )

    def resolve(self, path: str) -> Path:
        # resolve() follows symbolic links, so a link cannot lead outside.
        full = (self.folders[0] / Path(path).expanduser()).resolve()
        if not any(full.is_relative_to(folder) for folder in self.folders):
            allowed = ", ".join(map(str, self.folders))
            raise ValueError(
                f"{full} is outside the allowed folders. Allowed: {allowed}"
            )
        return full

    def source(self, path: str, suffixes: Sequence[str]) -> str:
        full = self.resolve(path)
        if full.suffix.lower() not in suffixes:
            raise ValueError(f"{full.name} is not one of: {', '.join(suffixes)}")
        if not full.is_file():
            raise ValueError(f"File not found: {full}")
        return str(full)

    def target(self, path: str, suffixes: Sequence[str], overwrite: bool) -> str:
        full = self.resolve(path)
        if full.suffix.lower() not in suffixes:
            raise ValueError(
                f"The output path must end in {' or '.join(suffixes)}: {full.name}"
            )
        if full.exists() and not overwrite:
            raise ValueError(
                f"{full} already exists. Choose another name, or ask the user "
                "before you set overwrite to true."
            )
        full.parent.mkdir(parents=True, exist_ok=True)
        return str(full)


def report_errors(tool: Callable) -> Callable:
    """Passes expected errors on to the agent. The SDK hides the text of others."""

    @functools.wraps(tool)
    def wrapper(*args, **kwargs):
        try:
            return tool(*args, **kwargs)
        except (ValueError, OSError) as e:
            raise ToolError(str(e)) from e

    return wrapper


def photo_advice(gray: np.ndarray) -> list[str]:
    """Suggests settings from the brightness of a photo."""
    advice = []
    low, high = np.percentile(gray, [1, 99])
    if high - low < 20:
        advice.append("Almost no contrast. Use another photo.")
    elif gray.max() - gray.min() < 200:
        advice.append("Low contrast. Set normalize to true.")
    elif high - low < 150:
        advice.append("Most of the photo is close in brightness. Try enhance.")
    if gray.mean() < 70:
        advice.append("Dark photo. The lithophane will be thick and dim.")
    if min(gray.shape) < 300:
        advice.append("Small photo. Detail will look soft above about 60 mm.")
    return advice


def lithophane_settings(
    shape: Shape,
    width_mm: float | None,
    height_mm: float | None,
    diameter_mm: float | None,
    angle: float,
    frame_width_mm: float,
    outline_path: str | None,
    loop_mm: float,
    **common,
) -> tuple[Callable, dict]:
    """Picks the function for a shape, with its arguments."""
    settings = {
        "width_mm": width_mm,
        "height_mm": height_mm,
        "frame_thick_mm": frame_width_mm,
        **common,
    }
    if shape in ("curved", "cylinder"):
        if outline_path is not None or loop_mm:
            raise ValueError("outline_path and loop_mm are for flat shapes only.")
        settings["angle"] = 360.0 if shape == "cylinder" else angle
        settings["diameter_mm"] = diameter_mm
        return curved_lithophane, settings
    if diameter_mm is not None:
        raise ValueError("diameter_mm is for curved shapes. Set width_mm instead.")
    settings.update(shape=shape, outline_path=outline_path, loop_mm=loop_mm)
    return flat_lithophane, settings


def color_settings(
    absorption_per_mm: float, color_absorption: list[float] | None, **settings
) -> dict:
    return {
        "absorption_per_mm": absorption_per_mm,
        "color_absorption": tuple(color_absorption or [COLOR_ABSORPTION_PER_MM] * 3),
        **settings,
    }


def save_model(mesh, path: str) -> ModelReport:
    save_mesh(mesh, path)
    return ModelReport(**model_facts(mesh, path))


def model_facts(mesh, path: str) -> dict:
    stats = get_mesh_stats(mesh)
    return dict(
        path=path,
        width_mm=stats["width_mm"],
        height_mm=stats["height_mm"],
        depth_mm=stats["depth_mm"],
        triangles=stats["facets"],
        file_size_mb=round(Path(path).stat().st_size / 1e6, 2),
        pla_weight_grams=stats["weight_grams"],
    )


def create_server(folders: Sequence[str | Path]) -> MCPServer:
    """Builds the server. Its tools only touch files inside the given folders."""
    workspace = Workspace(folders)
    server = MCPServer(
        "lumina",
        title="Lumina",
        version=__version__,
        instructions=INSTRUCTIONS
        + "- Allowed folders: "
        + ", ".join(map(str, workspace.folders))
        + "\n",
        website_url="https://atacanymc.com.tr/lumina/",
        log_level="WARNING",
    )

    def find_outline(path: str | None) -> str | None:
        return None if path is None else workspace.source(path, PHOTO_SUFFIXES)

    @server.tool(title="Inspect a photo", annotations=READ_ONLY)
    @report_errors
    def inspect_photo(photo_path: PhotoPath) -> PhotoReport:
        """Measures a photo and suggests lithophane settings for it."""
        gray = read_image(workspace.source(photo_path, PHOTO_SUFFIXES), True)
        height, width = gray.shape
        default_width, default_height = fit_dimensions(width, height, None, None, 1.0)
        return PhotoReport(
            width_px=width,
            height_px=height,
            darkest=int(gray.min()),
            brightest=int(gray.max()),
            average_brightness=round(float(gray.mean())),
            default_width_mm=round(default_width, 1),
            default_height_mm=round(default_height, 1),
            advice=photo_advice(gray),
        )

    @server.tool(
        title="Preview a lithophane", annotations=READ_ONLY, structured_output=False
    )
    @report_errors
    def preview_lithophane(
        photo_path: PhotoPath,
        shape: Shape = "rect",
        width_mm: Width = None,
        height_mm: Height = None,
        crop: Crop = False,
        crop_x: CropX = 0.5,
        crop_y: CropY = 0.5,
        diameter_mm: Annotated[
            float | None,
            Field(description="Inner diameter in mm, for curved and cylinder only."),
        ] = None,
        angle: Annotated[
            float, Field(description="Arc in degrees, for curved only.", ge=10, le=360)
        ] = 120.0,
        normalize: Normalize = False,
        enhance: Enhance = False,
        brightness: Brightness = 0.0,
        contrast: Contrast = 0.0,
        absorption_per_mm: Absorption = None,
        caption: Caption = None,
        caption_height_mm: CaptionHeight = DEFAULT_CAPTION_MM,
        outline_path: Outline = None,
        loop_mm: Loop = 0.0,
        mirror: Mirror = False,
        min_thickness_mm: MinThickness = 0.5,
        max_thickness_mm: MaxThickness = 3.0,
        frame_width_mm: FrameWidth = 1.0,
    ) -> Image:
        """Shows how a lithophane would look with a lamp behind it. Saves nothing.

        Takes the same settings as create_lithophane. The light is simulated, and
        curved shapes are shown unrolled.
        """
        _, settings = lithophane_settings(
            shape,
            width_mm,
            height_mm,
            diameter_mm,
            angle,
            frame_width_mm,
            find_outline(outline_path),
            loop_mm,
            crop=crop,
            crop_x=crop_x,
            crop_y=crop_y,
            normalize=normalize,
            enhance=enhance,
            brightness=brightness,
            contrast=contrast,
            absorption_per_mm=absorption_per_mm,
            caption=caption,
            caption_height_mm=caption_height_mm,
            mirror=mirror,
            min_thickness=min_thickness_mm,
            max_thickness=max_thickness_mm,
        )
        photo = workspace.source(photo_path, PHOTO_SUFFIXES)
        picture = render_backlit(photo, **settings)
        return Image(data=cv2.imencode(".png", picture)[1].tobytes(), format="png")

    @server.tool(title="Create a lithophane", annotations=WRITES_FILE)
    @report_errors
    def create_lithophane(
        photo_path: PhotoPath,
        output_path: ModelPath,
        shape: Annotated[
            Shape,
            Field(
                description="rect, circle and heart are flat. curved stands on its own. "
                "cylinder is a closed lampshade."
            ),
        ] = "rect",
        width_mm: Width = None,
        height_mm: Height = None,
        crop: Crop = False,
        crop_x: CropX = 0.5,
        crop_y: CropY = 0.5,
        diameter_mm: Annotated[
            float | None,
            Field(
                description="Inner diameter in mm, for curved and cylinder only. "
                "Use it instead of width_mm."
            ),
        ] = None,
        angle: Annotated[
            float, Field(description="Arc in degrees, for curved only.", ge=10, le=360)
        ] = 120.0,
        normalize: Normalize = False,
        enhance: Enhance = False,
        brightness: Brightness = 0.0,
        contrast: Contrast = 0.0,
        absorption_per_mm: Absorption = None,
        caption: Caption = None,
        caption_height_mm: CaptionHeight = DEFAULT_CAPTION_MM,
        outline_path: Outline = None,
        loop_mm: Loop = 0.0,
        mirror: Mirror = False,
        min_thickness_mm: MinThickness = 0.5,
        max_thickness_mm: MaxThickness = 3.0,
        frame_width_mm: FrameWidth = 1.0,
        frame_height_mm: Annotated[
            float,
            Field(description="How far the frame rises above the image in mm.", ge=0),
        ] = 2.0,
        resolution: Annotated[
            int,
            Field(
                description="Pixels per mm. 3 is enough for a 0.4 mm nozzle.",
                ge=1,
                le=20,
            ),
        ] = 5,
        allow_large_file: Annotated[
            bool,
            Field(description="Allow an STL above 250 MB. Ask the user first."),
        ] = False,
        overwrite: Overwrite = False,
    ) -> ModelReport:
        """Turns a photo into a 3D-printable STL or 3MF file.

        With neither width nor height, the result fits within 100 x 150 mm.
        """
        build, settings = lithophane_settings(
            shape,
            width_mm,
            height_mm,
            diameter_mm,
            angle,
            frame_width_mm,
            find_outline(outline_path),
            loop_mm,
            crop=crop,
            crop_x=crop_x,
            crop_y=crop_y,
            normalize=normalize,
            enhance=enhance,
            brightness=brightness,
            contrast=contrast,
            absorption_per_mm=absorption_per_mm,
            caption=caption,
            caption_height_mm=caption_height_mm,
            mirror=mirror,
            min_thickness=min_thickness_mm,
            max_thickness=max_thickness_mm,
            frame_height_mm=frame_height_mm,
            resolution=resolution,
        )
        photo = workspace.source(photo_path, PHOTO_SUFFIXES)
        size = expected_stl_bytes(photo, settings)
        if size > LARGE_STL_BYTES and not allow_large_file:
            raise ValueError(
                f"The STL would be about {size / 1e6:.0f} MB. Lower the resolution or "
                "the size, or ask the user before you set allow_large_file to true."
            )
        target = workspace.target(output_path, MESH_SUFFIXES, overwrite)
        return save_model(build(photo, **settings), target)

    @server.tool(
        title="Preview a color lithophane",
        annotations=READ_ONLY,
        structured_output=False,
    )
    @report_errors
    def preview_color_lithophane(
        photo_path: PhotoPath,
        width_mm: Width = None,
        height_mm: Height = None,
        crop: Crop = False,
        crop_x: CropX = 0.5,
        crop_y: CropY = 0.5,
        brightness: Brightness = 0.0,
        contrast: Contrast = 0.0,
        mirror: Mirror = False,
        absorption_per_mm: WhiteAbsorption = ABSORPTION_PER_MM,
        color_absorption: ColorAbsorption = None,
        color_layers: ColorLayers = 5,
        layer_height_mm: LayerHeight = 0.12,
        min_thickness_mm: MinThickness = 0.4,
        max_thickness_mm: MaxThickness = 2.4,
        frame_width_mm: FrameWidth = 2.0,
    ) -> Image:
        """Shows how a color lithophane would look with a lamp behind it. Saves nothing.

        Takes the same settings as create_color_lithophane. The colors are simulated
        and have not been compared with a print yet.
        """
        settings = color_settings(
            absorption_per_mm,
            color_absorption,
            width_mm=width_mm,
            height_mm=height_mm,
            crop=crop,
            crop_x=crop_x,
            crop_y=crop_y,
            brightness=brightness,
            contrast=contrast,
            mirror=mirror,
            color_layers=color_layers,
            layer_mm=layer_height_mm,
            min_thickness=min_thickness_mm,
            max_thickness=max_thickness_mm,
            frame_thick_mm=frame_width_mm,
        )
        photo = workspace.source(photo_path, PHOTO_SUFFIXES)
        picture = render_color(photo, **settings)
        return Image(data=cv2.imencode(".png", picture)[1].tobytes(), format="png")

    @server.tool(title="Create a color lithophane", annotations=WRITES_FILE)
    @report_errors
    def create_color_lithophane(
        photo_path: PhotoPath,
        output_path: Annotated[
            str, Field(description="Where to save the model. Ends in .3mf.")
        ],
        width_mm: Width = None,
        height_mm: Height = None,
        crop: Crop = False,
        crop_x: CropX = 0.5,
        crop_y: CropY = 0.5,
        brightness: Brightness = 0.0,
        contrast: Contrast = 0.0,
        mirror: Mirror = False,
        absorption_per_mm: WhiteAbsorption = ABSORPTION_PER_MM,
        color_absorption: ColorAbsorption = None,
        color_layers: ColorLayers = 5,
        layer_height_mm: LayerHeight = 0.12,
        min_thickness_mm: MinThickness = 0.4,
        max_thickness_mm: MaxThickness = 2.4,
        frame_width_mm: FrameWidth = 2.0,
        resolution: Annotated[
            int,
            Field(description="Pixels per mm of the white relief.", ge=1, le=20),
        ] = 5,
        allow_large_file: Annotated[
            bool,
            Field(description="Allow a model above 250 MB as STL. Ask the user first."),
        ] = False,
        overwrite: Overwrite = False,
    ) -> ColorReport:
        """Turns a photo into a flat color lithophane for a multi-color printer.

        It prints lying flat, from white, yellow, magenta and cyan filament in slots 1
        to 4. No color lithophane from Lumina has been test printed yet, so tell the
        user and suggest a small one first.
        """
        settings = color_settings(
            absorption_per_mm,
            color_absorption,
            width_mm=width_mm,
            height_mm=height_mm,
            crop=crop,
            crop_x=crop_x,
            crop_y=crop_y,
            brightness=brightness,
            contrast=contrast,
            mirror=mirror,
            color_layers=color_layers,
            layer_mm=layer_height_mm,
            min_thickness=min_thickness_mm,
            max_thickness=max_thickness_mm,
            frame_thick_mm=frame_width_mm,
            resolution=resolution,
        )
        photo = workspace.source(photo_path, PHOTO_SUFFIXES)
        size = expected_color_bytes(photo, settings)
        if size > LARGE_STL_BYTES and not allow_large_file:
            raise ValueError(
                f"The model would be about {size / 1e6:.0f} MB as STL. Lower the "
                "resolution or the size, or ask the user before you set "
                "allow_large_file to true."
            )
        target = workspace.target(output_path, [".3mf"], overwrite)
        parts = color_lithophane(photo, **settings)
        save_color_3mf(parts, target)
        whole = stl_mesh.Mesh(np.concatenate([part.data for part in parts.values()]))
        return ColorReport(
            **model_facts(whole, target),
            filaments=[name for name in parts if name != "relief"],
            first_layer_mm=BASE_MM,
            layer_height_mm=layer_height_mm,
        )

    @server.tool(title="Draw a Spiral Betty", annotations=WRITES_FILE)
    @report_errors
    def create_spiral_betty(
        photo_path: PhotoPath,
        output_path: Annotated[str, Field(description="Where to save the .png file.")],
        radius_mm: Annotated[
            float, Field(description="Radius in mm.", gt=0, le=500)
        ] = 100.0,
        lines: Annotated[
            int, Field(description="Turns of the spiral.", ge=1, le=300)
        ] = 60,
        resolution: Annotated[
            int, Field(description="Pixels per mm.", ge=1, le=20)
        ] = 5,
        overwrite: Overwrite = False,
    ) -> FileReport:
        """Draws a photo as one spiral line that thickens in the shadows, as a PNG.

        The PNG can be printed on paper or passed to create_lithophane.
        """
        photo = workspace.source(photo_path, PHOTO_SUFFIXES)
        target = workspace.target(output_path, [".png"], overwrite)
        drawing = generate_spiral_betty_png(photo, radius_mm, resolution, lines)
        write_image(target, drawing)
        return FileReport(path=target)

    @server.tool(title="Create a tea-light base", annotations=WRITES_FILE)
    @report_errors
    def create_tealight_base(
        output_path: ModelPath,
        shade_diameter_mm: Annotated[
            float,
            Field(description="Same diameter_mm as the cylinder lampshade."),
        ],
        light_diameter_mm: Annotated[
            float, Field(description="Diameter of the LED tea light in mm.")
        ] = 38.0,
        tolerance_mm: Tolerance = 0.3,
        overwrite: Overwrite = False,
    ) -> ModelReport:
        """Makes a base that holds an LED tea light inside a cylinder lampshade."""
        mesh = tealight_base(shade_diameter_mm, light_diameter_mm, tolerance_mm)
        return save_model(mesh, workspace.target(output_path, MESH_SUFFIXES, overwrite))

    @server.tool(title="Create a nightlight clip", annotations=WRITES_FILE)
    @report_errors
    def create_nightlight_clip(
        output_path: ModelPath,
        socket_diameter_mm: Annotated[
            float, Field(description="Measured diameter of the lamp holder in mm.")
        ],
        panel_thickness_mm: Annotated[
            float,
            Field(description="Panel thickness at the bottom, frame included, in mm."),
        ] = 5.0,
        width_mm: Annotated[
            float, Field(description="Width of the slot in mm.")
        ] = 40.0,
        tolerance_mm: Tolerance = 0.3,
        overwrite: Overwrite = False,
    ) -> ModelReport:
        """Makes a clip that holds a flat panel in front of an LED nightlight."""
        mesh = nightlight_mount(
            socket_diameter_mm, panel_thickness_mm, width_mm, tolerance_mm
        )
        return save_model(mesh, workspace.target(output_path, MESH_SUFFIXES, overwrite))

    @server.tool(title="Create a 3D viewer page", annotations=WRITES_FILE)
    @report_errors
    def create_viewer_page(
        stl_path: Annotated[str, Field(description="Path to an STL file.")],
        output_path: Annotated[str, Field(description="Where to save the .html file.")],
        overwrite: Overwrite = False,
    ) -> FileReport:
        """Writes one offline HTML file that shows an STL in 3D with a lamp behind it.

        Give the user the path to open in a browser.
        """
        source = workspace.source(stl_path, [".stl"])
        target = workspace.target(output_path, [".html"], overwrite)
        return FileReport(path=open_viewer(source, target, open_browser=False))

    return server
