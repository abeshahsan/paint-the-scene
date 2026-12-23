from transformers import Mask2FormerForUniversalSegmentation

MODEL_NAME = "facebook/mask2former-swin-large-ade-semantic"


class Mask2FormerModel:
    # This model was trained with a shorter side of 640 pixels.
    short_side = 640

    def __init__(self, device):
        self.device = device
        self.model = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL_NAME)
        self.model.to(device)
        self.model.eval()  # inference mode: turns off dropout

    def get_scores(self, pixels):
        """Return one score per class for every position: (1, 150, height, width).

        Mask2Former does not score pixels directly. It proposes 100 regions, and
        for each region it answers two questions: which class is it, and which
        pixels belong to it. We combine the two answers into scores per pixel.
        """
        output = self.model(pixels)

        # Which class is each region? (100 regions, 150 classes + "nothing")
        class_probs = output.class_queries_logits[0].softmax(dim=1)
        class_probs = class_probs[:, :150]  # drop "nothing", it is the last one

        # Which pixels belong to each region? (100 regions, height, width)
        region_masks = output.masks_queries_logits[0].sigmoid()
        regions, height, width = region_masks.shape

        # Score of a class at a pixel = the sum over all regions of
        # (region is this class) x (pixel is in this region).
        # That sum is a matrix product: (150, 100) @ (100, pixels) = (150, pixels)
        region_masks = region_masks.reshape(regions, height * width)
        scores = class_probs.T @ region_masks

        return scores.reshape(1, 150, height, width)
