from math import floor
from pathlib import Path
from typing import Optional, Set
from warnings import warn

import click
import smallestenclosingcircle
from PIL import Image, ImageDraw
from ansi.colour import fx, fg
from tqdm import tqdm


def _get_opaque_pixel_coordinates(mask: Image.Image, silent: bool = False) -> Set[tuple[int, int]]:
    """
    Gets the coordinates of all the pixels in a provided image whose alpha channel has a value of more than 0.

    :param mask: Image to get the coordinates from.
    :type mask: PIL.Image.Image
    :param silent: If set to True, hides the progress bar.
    :type silent: Image.Image
    :return: Set of all the opaque pixel coordinates.
    :rtype: Set[tuple[int, int]]
    """
    mask_data = mask.load()
    output = set()

    def add_point_if_opaque(coordinates):
        if mask_data[coordinates][3] > 0:
            output.add(coordinates)

    for x in tqdm(range(mask.width), "Getting all opaque pixel coordinates", disable=silent):
        for y in range(mask.height):
            add_point_if_opaque((x, y))

    return output


def crop(image: Image.Image, mask: Optional[Image.Image] = None, extra_radius: int = 0) -> Image.Image:
    """
    Crops a provided image such that its entire opaque contents can be displayed in a circle.

    :param image: The image to crop.
    :type image: PIL.Image.Image
    :param mask: If provided, crops *image* based on the opacity of *mask*. Can be used to preserve a background.
    :type mask: Optional[PIL.Image.Image], optional
    :param extra_radius: Additional radius added to the circle, to create a gap between the edge of the image's content and the edge of the circle.
    :type extra_radius: int
    :return: Cropped image.
    :rtype: PIL.Image.Image
    """
    if mask is None:
        mask = image

    if image.size != mask.size:
        warn(
            fg.red(
                f"Input image and mask aren't the same size "
                f"({fg.red(fx.underline(str(image.size)))} vs {fg.red(fx.underline(str(mask.size)))}). "
                f"I won't {fg.red(fx.italic('stop'))} you but you shouldn't do that lol"
            )
        )

    opaque_points = _get_opaque_pixel_coordinates(mask)
    center_x, center_y, radius = smallestenclosingcircle.make_circle(opaque_points)
    radius += extra_radius

    min_x = floor(center_x - radius)
    min_y = floor(center_y - radius)
    max_x = floor(center_x + radius)
    max_y = floor(center_y + radius)

    image = image.crop((min_x, min_y, max_x, max_y))
    return image


def _cut_this_out(image: Image.Image) -> None:
    """
    Makes the outside of the enclosing circle of an image transparent.

    :param image: The image to be modified.
    :type image: PIL.Image.Image
    """
    circle_mask = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(circle_mask)
    draw.circle((image.width // 2, image.height // 2), radius=image.width // 2, fill="black")
    image.putalpha(circle_mask.getchannel("A"))


@click.command()
@click.option("--mask-filename", "--mask", "-m", default=None, type=click.Path(exists=True),
              help="If provided, crops the main image based on the opacity of the mask image. Can be used to preserve a background.")
@click.option("--cut-out", "--cutout", "-c", is_flag=True,
              help="Makes the outside of the enclosing circle of the image transparent. (though, if you don't use a mask, it will already be transparent)")
@click.option("--extra-radius", "-r", type=int, default=0,
              help="Additional radius added to the circle, to create a gap between the edge of the image's content and the edge of the circle.")
@click.option("--output-filename", "--output", "-o", default=None, type=click.Path(),
              help="Where to save the cropped image. If not provided, defaults to '[input filename stem]_cropped.png")
@click.argument("input-filename", type=click.Path(exists=True))
def cli_entry(
        mask_filename: Optional[click.Path],
        cut_out: bool,
        extra_radius: int,
        output_filename: Optional[click.Path],
        input_filename: click.Path
) -> None:
    """
    Crops an image at INPUT_FILENAME.
    """
    input_filename = Path(str(input_filename))

    if mask_filename is not None:
        mask = Image.open(str(mask_filename)).convert("RGBA")
    else:
        mask = None

    image = Image.open(input_filename).convert("RGBA")
    image = crop(image, mask=mask, extra_radius=extra_radius)

    if cut_out:
        _cut_this_out(image)

    if output_filename is None:
        output_filename = input_filename / ".." / f"{input_filename.stem}_cropped.png"

    image.save(output_filename)


if __name__ == '__main__':
    cli_entry()
