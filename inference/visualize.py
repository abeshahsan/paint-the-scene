import numpy as np
from PIL import Image

from inference.classes import CLASSES


def color_mask(classes):
    """Turn class numbers (height, width) into a picture, one colour per class."""
    # The picture keeps the class numbers as they are, plus a table (a palette) that
    # says which colour each number has. One number per pixel instead of three
    # (r, g, b), so saving it as PNG is much faster.
    colors = np.array([color for name, color in CLASSES], dtype=np.uint8)
    mask = Image.fromarray(classes)
    mask.putpalette(colors.flatten().tolist())
    return mask


def find_classes(classes):
    """List the classes in the photo, largest first: name, colour, share in percent."""
    # How many pixels have the number 0, how many have 1, and so on.
    counts = Image.fromarray(classes).histogram()

    found = []
    for (name, (r, g, b)), count in zip(CLASSES, counts):
        if count > 0:
            found.append(
                {
                    "name": name,
                    "color": f"#{r:02x}{g:02x}{b:02x}",  # the way CSS writes colours
                    "percent": round(100 * count / classes.size, 2),
                }
            )

    found.sort(key=lambda item: item["percent"], reverse=True)
    return found
