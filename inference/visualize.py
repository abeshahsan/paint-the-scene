import numpy as np
from PIL import Image

from inference.classes import CLASSES


def color_mask(classes):
    """Turn class numbers (height, width) into a picture, one colour per class."""
    # A table with one row (r, g, b) per class. Indexing it with the class numbers
    # looks up the colour of every pixel at once.
    colors = np.array([color for name, color in CLASSES], dtype=np.uint8)
    return Image.fromarray(colors[classes])


def find_classes(classes):
    """List the classes in the photo, largest first: name, colour, share in percent."""
    counts = np.bincount(classes.flatten(), minlength=len(CLASSES))

    found = []
    for (name, (r, g, b)), count in zip(CLASSES, counts):
        if count > 0:
            found.append(
                {
                    "name": name,
                    "color": f"#{r:02x}{g:02x}{b:02x}",  # the way CSS writes colours
                    "percent": round(100 * int(count) / classes.size, 2),
                }
            )

    found.sort(key=lambda item: item["percent"], reverse=True)
    return found
