import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

# Average colour and spread of the ImageNet photos.
# The models were trained on photos normalised with these numbers.
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

# The scores hold 150 numbers per pixel, so a full size phone photo would need
# several GB of memory. The class of each pixel is picked at this size at most.
MAX_SCORE_SIDE = 1024


def prepare_image(image, short_side):
    """Turn a photo into the tensor a model expects: (1, 3, height, width)."""
    width, height = image.size

    # Same scale for both sides, so the photo keeps its shape.
    scale = short_side / min(width, height)

    # A very long photo (a panorama) would become huge, so limit the longer side.
    longest = max(width, height) * scale
    if longest > 4 * short_side:
        scale = scale * (4 * short_side) / longest

    # The models shrink the photo by 32 inside, so use multiples of 32.
    new_width = max(32, round(width * scale / 32) * 32)
    new_height = max(32, round(height * scale / 32) * 32)
    image = image.resize((new_width, new_height), Image.Resampling.BILINEAR)

    pixels = np.array(image, dtype=np.float32) / 255
    pixels = (pixels - IMAGENET_MEAN) / IMAGENET_STD

    pixels = torch.from_numpy(pixels)
    pixels = pixels.permute(2, 0, 1)  # (height, width, 3) -> (3, height, width)
    return pixels.unsqueeze(0)  # add the batch dimension


def pick_classes(model, pixels, photo_size):
    """Run the model. Returns the class of every pixel, at 1024 pixels at most.

    This is the only part that uses the GPU.
    """
    width, height = photo_size

    # Size at which the class of each pixel is picked.
    scale = min(1, MAX_SCORE_SIDE / max(width, height))
    score_size = (max(1, round(height * scale)), max(1, round(width * scale)))

    pixels = pixels.to(model.device)
    on_gpu = model.device == "cuda"

    with torch.no_grad():
        # On a GPU, use 16-bit numbers where they are precise enough. They are
        # faster than the usual 32-bit ones, PyTorch knows where they are safe.
        with torch.autocast("cuda", dtype=torch.float16, enabled=on_gpu):
            scores = model.get_scores(pixels)

        # The scores come out smaller than the photo. Enlarge them first and pick
        # the class after that: the edges come out smooth instead of blocky.
        scores = F.interpolate(
            scores.float(), size=score_size, mode="bilinear", align_corners=False
        )
        classes = scores.argmax(dim=1)[0]

    return classes.cpu().numpy().astype(np.uint8)


def enlarge_classes(classes, photo_size):
    """Bring the class numbers to the size of the photo."""
    # Class numbers must not be mixed, so this resize copies the nearest pixel.
    class_image = Image.fromarray(classes)
    class_image = class_image.resize(photo_size, Image.Resampling.NEAREST)
    return np.array(class_image)


def run_inference(model, image):
    """All three steps: the class number of every pixel of the photo."""
    pixels = prepare_image(image, model.short_side)
    classes = pick_classes(model, pixels, image.size)
    return enlarge_classes(classes, image.size)
