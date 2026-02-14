import sysconfig
import threading
from pathlib import Path

from PIL import Image
import click

def get_opaque_points(image: Image.Image):
    image_data = image.load()
    output = set()

    def add_point_if_opaque(coordinates):
        if image_data[coordinates][3] > 0:
            output.add(coordinates)

    threads = []
    for x in range(image.width):
        for y in range(image.height):
            thread = threading.Thread(target=add_point_if_opaque, args=((x, y),))
            threads.append(thread)
            thread.start()

    for thread in threads:
        thread.join()

    return output


def crop(image: Image.Image):
    opaque_points = get_opaque_points(image)
    print(opaque_points)
    print(len(opaque_points))


@click.command()
@click.argument("image_path")
def main(image_path: str):
    image_path = Path(image_path)
    image = Image.open(image_path).convert("RGBA")
    crop(image)


if __name__ == '__main__':
    print(sysconfig.get_config_var("Py_GIL_DISABLED"))
    main()
