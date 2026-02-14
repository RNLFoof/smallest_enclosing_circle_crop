import sys
from math import floor
from pathlib import Path

import click
import smallestenclosingcircle
from PIL import Image
from tqdm import tqdm


def get_opaque_points(image: Image.Image):
    image_data = image.load()
    output = set()

    def add_point_if_opaque(coordinates):
        if image_data[coordinates][3] > 0:
            output.add(coordinates)

    threads = []
    for x in tqdm(range(image.width)):
        for y in range(image.height):
            add_point_if_opaque((x, y))
            # thread = threading.Thread(target=add_point_if_opaque, args=((x, y),))
            # threads.append(thread)
            # thread.start()

    for thread in tqdm(threads):
        thread.join()

    return output


def crop(image: Image.Image):
    opaque_points = get_opaque_points(image)
    center_x, center_y, radius = smallestenclosingcircle.make_circle(opaque_points)
    print(opaque_points)
    print(len(opaque_points))
    print(center_x, center_y, radius)

    min_x = floor(center_x - radius)
    min_y = floor(center_y - radius)
    max_x = floor(center_x + radius)
    max_y = floor(center_y + radius)

    image = image.crop((min_x, min_y, max_x, max_y))
    image.show()


@click.command()
@click.argument("image_path")
def main(image_path: str):
    image_path = Path(image_path)
    image = Image.open(image_path).convert("RGBA")
    crop(image)


if __name__ == '__main__':
    print(sys._is_gil_enabled())
    main()
