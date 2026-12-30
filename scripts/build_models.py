"""Make the TensorRT files for the Fast and Balanced models.

For each model:
1. Export it to ONNX, a standard file format for models. TensorRT can read that.
2. Build a TensorRT file from it. It only fits the kind of GPU it is built on,
   so run this again on another computer or after changing the GPU.
3. Compare it with PyTorch, and delete it if it gives other answers.

Needs an NVIDIA GPU and the packages in requirements-fast.txt.
Run from the project folder:
    python -m scripts.build_models
"""

import argparse
from pathlib import Path

import torch
from PIL import Image

from inference.predictor import pick_classes, prepare_image
from utils.constants import PROJECT_ROOT
from utils.model_utils import TENSORRT_MAX_SIDE, load_model, model_file

# Accurate isn't here: its TensorRT file gave wrong answers for many photo shapes.
MODELS = ["fast", "balanced"]

TEST_PHOTO = Path(PROJECT_ROOT) / "images" / "result.png"
TEST_SIZES = [(800, 600), (600, 800), (600, 600), (1000, 600)]  # width, height
MIN_SAME = 0.98  # share of pixels that must get the same class as with PyTorch


class ScoresOnly(torch.nn.Module):
    """The exporter wants a network that takes a tensor and returns a tensor."""

    def __init__(self, model):
        super().__init__()
        self.network = model.model
        self.get_scores = model.get_scores

    def forward(self, pixels):
        return self.get_scores(pixels)


def export_onnx(model_type):
    """Follow one example photo through the model and write down every step."""
    model = load_model(model_type)
    model.model.half()  # 16-bit numbers

    # Only the size of the example matters, so random numbers are fine.
    example = torch.randn(1, 3, 512, 704).to(model.device).half()

    # Without this, the file would only accept photos of exactly 512 x 704.
    any_size = torch.export.Dim.DYNAMIC
    sizes = ({2: any_size, 3: any_size},)  # side 2 is the height, side 3 the width

    torch.onnx.export(
        ScoresOnly(model).eval(),
        (example,),
        model_file(model_type, "onnx"),
        input_names=["pixels"],
        output_names=["scores"],
        dynamic_shapes=sizes,
        external_data=False,  # keep the weights inside the same file
    )


def build_tensorrt(model_type):
    """Let TensorRT find the fastest way to run the ONNX file on this GPU."""
    import tensorrt

    torch.cuda.init()
    logger = tensorrt.Logger(tensorrt.Logger.ERROR)
    builder = tensorrt.Builder(logger)

    # "Strongly typed": keep the 16-bit numbers of the ONNX file as they are.
    strongly_typed = 1 << int(tensorrt.NetworkDefinitionCreationFlag.STRONGLY_TYPED)
    network = builder.create_network(strongly_typed)
    parser = tensorrt.OnnxParser(network, logger)
    if not parser.parse(model_file(model_type, "onnx").read_bytes()):
        raise RuntimeError("TensorRT could not read the ONNX file")

    # The photo sizes to expect: smallest, most common, largest.
    profile = builder.create_optimization_profile()
    profile.set_shape(
        "pixels", (1, 3, 32, 32), (1, 3, 512, 704), (1, 3, TENSORRT_MAX_SIDE, TENSORRT_MAX_SIDE)
    )
    config = builder.create_builder_config()
    config.add_optimization_profile(profile)

    engine = builder.build_serialized_network(network, config)
    if engine is None:
        raise RuntimeError("TensorRT could not build the model")
    model_file(model_type, "tensorrt").write_bytes(bytes(engine))


def check(model_type):
    """Compare the new file with PyTorch on one photo in several shapes."""
    expected_model = load_model(model_type)
    new_model = load_model(model_type, "tensorrt")
    photo = Image.open(TEST_PHOTO).convert("RGB")

    lowest = 1.0
    for size in TEST_SIZES:
        pixels = prepare_image(photo.resize(size), new_model.short_side)
        expected = pick_classes(expected_model, pixels, size)
        actual = pick_classes(new_model, pixels, size)
        same = (expected == actual).float().mean().item()
        lowest = min(lowest, same)
    return lowest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", choices=MODELS, default=MODELS)
    args = parser.parse_args()

    for model_type in args.models:
        print(f"{model_type}: exporting to ONNX...", flush=True)
        export_onnx(model_type)

        print(f"{model_type}: building for this GPU, 1 to 2 minutes...", flush=True)
        build_tensorrt(model_type)
        model_file(model_type, "onnx").unlink()  # only needed for the build

        same = check(model_type)
        print(f"{model_type}: agrees with PyTorch on {same:.1%} of the pixels")
        if same < MIN_SAME:
            model_file(model_type, "tensorrt").unlink()
            raise SystemExit("That is too low, so the file was deleted.")


if __name__ == "__main__":
    main()
