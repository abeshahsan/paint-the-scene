import logging
from pathlib import Path

import torch

from models import DeepLabV3PlusModel, Mask2FormerModel, SegformerModel
from utils.constants import PROJECT_ROOT

logger = logging.getLogger(__name__)

# The user's choices and the model behind each one.
MODEL_TYPES = {
    "fast": SegformerModel,
    "balanced": DeepLabV3PlusModel,
    "accurate": Mask2FormerModel,
}

# The programs that can run a model, the fastest first. TensorRT needs a file made by
# scripts/build_models.py. PyTorch always works.
RUNTIMES = ["tensorrt", "pytorch"]

# The longest side a TensorRT file accepts. TensorRT keeps GPU memory ready for the
# largest photo it may get: 2048 would take about three times as much as 1024.
TENSORRT_MAX_SIDE = 1024

# Models that are already loaded, so each one is loaded only once.
loaded_models = {}


def model_file(model_type, runtime):
    """Where the file for a model is, for example saved_models/fast.tensorrt."""
    return Path(PROJECT_ROOT) / "saved_models" / f"{model_type}.{runtime}"


def load_model(model_type, runtime="pytorch"):
    """Load a model for one runtime. Raises an error if that isn't possible."""
    model_class = MODEL_TYPES[model_type]

    if runtime == "pytorch":
        device = "cuda" if torch.cuda.is_available() else "cpu"
        return model_class(device)

    path = model_file(model_type, runtime)
    if not path.exists():
        raise FileNotFoundError(f"no file {path.name}")

    # Imported here, because the app also works without TensorRT installed.
    from models.tensorrt_model import TensorRTModel

    return TensorRTModel(path, model_class.short_side)


def get_model(model_type, pixels, runtimes=RUNTIMES):
    """Return the model on the fastest runtime that works for this photo."""
    for runtime in runtimes:
        # Very wide photos don't fit the TensorRT files, they use PyTorch
        if runtime == "tensorrt" and max(pixels.shape) > TENSORRT_MAX_SIDE:
            continue

        key = (model_type, runtime)
        if key not in loaded_models:
            try:
                loaded_models[key] = load_model(model_type, runtime)
                logger.info("%s runs on %s", model_type, runtime)
            except Exception as error:
                if runtime == runtimes[-1]:
                    raise  # nothing left to try
                logger.warning("%s can't use %s: %s", model_type, runtime, error)
                loaded_models[key] = None  # don't try again for every photo

        if loaded_models[key] is not None:
            return loaded_models[key]
