from transformers import SegformerForSemanticSegmentation

MODEL_NAME = "nvidia/segformer-b1-finetuned-ade-512-512"


class SegformerModel:
    # The photo is resized so its shorter side has this many pixels.
    # 512 is the size this model was trained with.
    short_side = 512

    def __init__(self, device):
        self.device = device
        self.model = SegformerForSemanticSegmentation.from_pretrained(MODEL_NAME)
        self.model.to(device)
        self.model.eval()  # inference mode: turns off dropout

    def get_scores(self, pixels):
        """Return one score per class for every position: (1, 150, height, width)."""
        return self.model(pixels).logits
