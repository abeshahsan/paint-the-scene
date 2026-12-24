import pytorch_lightning as pl
import torch
from torch.nn.functional import interpolate

from training.metrics import ConfusionMatrix


class SegformerLitWrapper(pl.LightningModule):
    """Tells Lightning how to train SegFormer and how to check it.

    Lightning runs the loops. This class only says what happens with one batch.
    """

    def __init__(
        self, model, num_classes, ignore_index, learning_rate, weight_decay, power
    ):
        super().__init__()
        self.save_hyperparameters(ignore=["model"])
        self.model = model
        self.criterion = torch.nn.CrossEntropyLoss(ignore_index=ignore_index)

    def forward(self, images, size):
        """Return a score for every class at every pixel."""
        logits = self.model(images).logits
        # SegFormer answers at a quarter of the photo's width and height.
        return interpolate(logits, size=size, mode="bilinear", align_corners=False)

    def training_step(self, batch, batch_idx):
        images, masks = batch
        loss = self.criterion(self(images, masks.shape[1:]), masks)
        self.log("train_loss", loss, on_step=True, on_epoch=True, prog_bar=True)
        return loss

    def on_validation_epoch_start(self):
        self.matrix = ConfusionMatrix(self.hparams.num_classes)

    def validation_step(self, batch, batch_idx):
        images, masks = batch
        logits = self(images, masks.shape[1:])
        self.log("val_loss", self.criterion(logits, masks), prog_bar=True)

        predicted = logits.argmax(dim=1)
        self.matrix.add(
            predicted.cpu().numpy(), masks.cpu().numpy(), self.hparams.ignore_index
        )

    def on_validation_epoch_end(self):
        # Worked out once from all the photos. An average of the scores of single
        # batches would be a different, wrong number.
        self.log("val_miou", self.matrix.mean_iou(), prog_bar=True)
        self.log("val_accuracy", self.matrix.pixel_accuracy())

    def configure_optimizers(self):
        # The encoder already knows pictures, so it changes slowly. The decoder
        # starts from nothing, so it learns 10 times faster, as in the paper.
        lr = self.hparams.learning_rate
        optimizer = torch.optim.AdamW(
            [
                {"params": self.model.segformer.parameters(), "lr": lr},
                {"params": self.model.decode_head.parameters(), "lr": lr * 10},
            ],
            weight_decay=self.hparams.weight_decay,
        )
        # Bring the learning rate down to 0 over the whole run, a little every step.
        scheduler = torch.optim.lr_scheduler.PolynomialLR(
            optimizer,
            total_iters=self.trainer.estimated_stepping_batches,
            power=self.hparams.power,
        )
        return {
            "optimizer": optimizer,
            "lr_scheduler": {"scheduler": scheduler, "interval": "step"},
        }
