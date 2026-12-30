"""Measure the accuracy and speed of the app's models on ADE20K validation photos.

Run from the project folder:
    python -m scripts.eval                          all three models, all 2000 photos
    python -m scripts.eval --models fast --limit 50 a quick try
    python -m scripts.eval --pytorch                without TensorRT
"""

import argparse
import logging
import time
from pathlib import Path

import numpy as np
from PIL import Image

from inference.predictor import enlarge_classes, pick_classes, prepare_image
from training.metrics import ConfusionMatrix
from utils.constants import PROJECT_ROOT
from utils.model_utils import MODEL_TYPES, RUNTIMES, get_model, loaded_models

DATASET = Path(PROJECT_ROOT) / "data" / "ade20k" / "ADEChallengeData2016"
NUM_CLASSES = 150

# The first photos are slower because the GPU is still warming up.
WARM_UP_PHOTOS = 5


def load_truth(path):
    """Read the correct class of every pixel."""
    truth = np.array(Image.open(path), dtype=np.uint8)
    # In the files 0 means "not labelled" and the classes are 1 to 150. The models
    # use 0 to 149. Taking 1 away also turns 0 into 255, which we ignore.
    return truth - 1


def evaluate(name, runtimes, photo_paths):
    matrix = ConfusionMatrix(NUM_CLASSES)
    times = []

    for number, photo_path in enumerate(photo_paths, start=1):
        image = Image.open(photo_path).convert("RGB")
        truth_path = DATASET / "annotations" / "validation" / f"{photo_path.stem}.png"

        start = time.perf_counter()
        pixels = prepare_image(image, MODEL_TYPES[name].short_side)
        classes = pick_classes(get_model(name, pixels, runtimes), pixels, image.size)
        predicted = enlarge_classes(classes, image.size)
        times.append(time.perf_counter() - start)

        matrix.add(predicted, load_truth(truth_path))

        if number % 200 == 0:
            print(f"  {number} photos, mIoU so far {matrix.mean_iou():.1%}", flush=True)

    # The median is not pulled up by a few slow photos, unlike the average.
    milliseconds = np.median(times[WARM_UP_PHOTOS:]) * 1000
    return matrix.mean_iou(), matrix.pixel_accuracy(), milliseconds


def main():
    parser = argparse.ArgumentParser()
    choices = ["fast", "balanced", "accurate"]
    parser.add_argument("--models", nargs="+", choices=choices, default=choices)
    parser.add_argument("--pytorch", action="store_true", help="don't use TensorRT")
    parser.add_argument("--limit", type=int, help="use only this many photos")
    args = parser.parse_args()

    if args.limit is not None and args.limit <= WARM_UP_PHOTOS:
        parser.error(f"--limit must be more than {WARM_UP_PHOTOS}")

    photo_paths = sorted((DATASET / "images" / "validation").glob("*.jpg"))
    if not photo_paths:
        parser.error(f"no photos found, unpack ADE20K into {DATASET}")
    photo_paths = photo_paths[: args.limit]

    # By default the same choice as in the app: the fastest one that works
    runtimes = ["pytorch"] if args.pytorch else RUNTIMES

    logging.basicConfig(level=logging.INFO)  # shows which runtime is used
    results = []
    for name in args.models:
        print(f"{name}: {len(photo_paths)} photos", flush=True)
        results.append((name, *evaluate(name, runtimes, photo_paths)))
        loaded_models.clear()  # free the GPU's memory for the next model

    print(f"\n{'model':<10}{'mIoU':>8}{'pixels right':>15}{'time':>10}")
    for name, mean_iou, accuracy, milliseconds in results:
        print(f"{name:<10}{mean_iou:>8.1%}{accuracy:>15.1%}{milliseconds:>7.0f} ms")


if __name__ == "__main__":
    main()
