from math import floor
from pathlib import Path
from typing import Optional, Set
from warnings import warn

import click
import smallestenclosingcircle
from PIL import Image, ImageDraw
from ansi.colour import fx, fg
from tqdm import tqdm


def get_opaque_points(mask: Image.Image) -> Set[tuple[int, int]]:
    mask_data = mask.load()
    output = set()

    def add_point_if_opaque(coordinates):
        if mask_data[coordinates][3] > 0:
            output.add(coordinates)

    for x in tqdm(range(mask.width)):
        for y in range(mask.height):
            add_point_if_opaque((x, y))

    return output


def crop(image: Image.Image, mask: Optional[Image.Image] = None) -> Image.Image:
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

    opaque_points = get_opaque_points(mask)
    center_x, center_y, radius = smallestenclosingcircle.make_circle(opaque_points)

    min_x = floor(center_x - radius)
    min_y = floor(center_y - radius)
    max_x = floor(center_x + radius)
    max_y = floor(center_y + radius)

    image = image.crop((min_x, min_y, max_x, max_y))
    return image


def cut_this_out(image: Image.Image) -> Image.Image:
    circle_mask = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(circle_mask)
    draw.circle((image.width // 2, image.height // 2), radius=image.width // 2, fill="black")
    image.putalpha(circle_mask.getchannel("A"))
    return image


@click.command()
@click.option("--mask_filename", "--mask", "-m", default=None, type=click.Path(exists=True))
@click.option("--cut_out", "--cutout", "-c", is_flag=True)
@click.option("--output_filename", "--output", "-o", default=None, type=click.Path())
@click.argument("input_filename", type=click.Path(exists=True))
def main(
        mask_filename: Optional[click.Path],
        cut_out: bool,
        output_filename: Optional[click.Path],
        input_filename: click.Path
):
    input_filename = Path(str(input_filename))

    if mask_filename is not None:
        mask = Image.open(str(mask_filename)).convert("RGBA")
    else:
        mask = None

    image = Image.open(input_filename).convert("RGBA")
    image = crop(image, mask=mask)

    if cut_out:
        image = cut_this_out(image)

    if output_filename is None:
        output_filename = input_filename / ".." / f"{input_filename.stem}_cropped{input_filename.suffix}"

    image.save(output_filename)


if __name__ == '__main__':
    main()
