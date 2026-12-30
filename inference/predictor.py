import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

# Average colour and spread of the ImageNet photos.
# The models were trained on photos normalised with these numbers.
# Shape (3, 1, 1): one number per colour, used for every pixel.
IMAGENET_MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
IMAGENET_STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)

# The scores hold 150 numbers per pixel, so a full size phone photo would need
# several GB of memory. The class of each pixel is picked at this size at most.
MAX_SCORE_SIDE = 1024


def prepare_image(image, short_side):
    """Resize a photo and turn it into a tensor: (1, 3, height, width)."""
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

    pixels = torch.from_numpy(np.array(image))
    pixels = pixels.permute(2, 0, 1)  # (height, width, 3) -> (3, height, width)
    return pixels.unsqueeze(0)  # add the batch dimension


def pick_classes(model, pixels, photo_size):
    """Run the model. Returns the class of every pixel, at 1024 pixels at most.

    The result stays on the GPU, for enlarge_classes.
    """
    width, height = photo_size

    # Size at which the class of each pixel is picked.
    scale = min(1, MAX_SCORE_SIDE / max(width, height))
    score_size = (max(1, round(height * scale)), max(1, round(width * scale)))

    # Normalise the colours here and not in prepare_image: the GPU does it faster.
    pixels = pixels.to(model.device).float() / 255
    pixels = (pixels - IMAGENET_MEAN.to(model.device)) / IMAGENET_STD.to(model.device)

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

    return classes.to(torch.uint8)  # there are only 150 classes, 8 bits are enough


def enlarge_classes(classes, photo_size):
    """Bring the class numbers to the size of the photo."""
    width, height = photo_size

    # Class numbers must not be mixed, so this resize copies the nearest pixel.
    # It expects (batch, channel, height, width), so add two dimensions for it.
    classes = F.interpolate(
        classes[None, None], size=(height, width), mode="nearest-exact"
    )
    return classes[0, 0].cpu().numpy()
