import torch

from models import DeepLabV3PlusModel, Mask2FormerModel, SegformerModel

# The user's choices and the model behind each one.
MODEL_TYPES = {
    "fast": SegformerModel,
    "balanced": DeepLabV3PlusModel,
    "accurate": Mask2FormerModel,
}

# Models that are already loaded, so each one is loaded only once.
loaded_models = {}


def load_model(model_type):
    """Load the model for the user's choice: "fast", "balanced" or "accurate"."""
    device = "cuda" if torch.cuda.is_available() else "cpu"
    return MODEL_TYPES[model_type](device)


def get_model(model_type):
    """Return the model, loading it the first time it is asked for."""
    if model_type not in loaded_models:
        loaded_models[model_type] = load_model(model_type)
    return loaded_models[model_type]
