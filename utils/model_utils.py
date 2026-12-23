import torch

from models import DeepLabV3PlusModel, Mask2FormerModel, SegformerModel


def load_model(model_type):
    """Load the model for the user's choice: "fast", "balanced" or "accurate"."""
    device = "cuda" if torch.cuda.is_available() else "cpu"

    if model_type == "fast":
        return SegformerModel(device)
    elif model_type == "balanced":
        return DeepLabV3PlusModel(device)
    elif model_type == "accurate":
        return Mask2FormerModel(device)
    else:
        raise ValueError(f"Unknown model type: {model_type}")
