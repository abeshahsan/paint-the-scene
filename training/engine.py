import logging
from pathlib import Path

import pytorch_lightning as pl
from pytorch_lightning.callbacks import ModelCheckpoint
from pytorch_lightning.loggers import CSVLogger
from torch.utils.data import DataLoader
from transformers import SegformerForSemanticSegmentation

from datasets.segformer_dataset import ADE20KDataset
from datasets.transforms import SegformerTransform
from models.lit_wrappers import SegformerLitWrapper
from utils.constants import PROJECT_ROOT

logger = logging.getLogger(__name__)


def build_loaders(cfg):
    transform = SegformerTransform.from_pretrained(cfg.model.pretrained_name)
    root = Path(PROJECT_ROOT) / cfg.paths.dataset_root

    train_dataset = ADE20KDataset(
        root, cfg.paths.train_images, cfg.paths.train_masks, transform
    )
    val_dataset = ADE20KDataset(
        root, cfg.paths.val_images, cfg.paths.val_masks, transform
    )
    logger.info(
        "%d training photos, %d validation photos", len(train_dataset), len(val_dataset)
    )
    return (
        DataLoader(train_dataset, **cfg.dataloader.train),
        DataLoader(val_dataset, **cfg.dataloader.val),
    )


def build_model(cfg):
    # The encoder comes trained on ImageNet. The decoder is new, with random
    # weights, so transformers prints a list of "missing" decode_head weights.
    model = SegformerForSemanticSegmentation.from_pretrained(
        cfg.model.pretrained_name, num_labels=cfg.dataset.num_classes
    )
    # from_pretrained gives the model back ready for use, with dropout and batch
    # norm switched off. Lightning keeps it that way, so switch them on here.
    model.train()

    return SegformerLitWrapper(
        model=model,
        num_classes=cfg.dataset.num_classes,
        ignore_index=cfg.dataset.ignore_index,
        learning_rate=cfg.optimizer.learning_rate,
        weight_decay=cfg.optimizer.weight_decay,
        power=cfg.scheduler.power,
    )


def run_training(cfg, output_dir):
    pl.seed_everything(cfg.seed, workers=True)

    train_loader, val_loader = build_loaders(cfg)
    lit_model = build_model(cfg)

    checkpoint = ModelCheckpoint(dirpath=f"{output_dir}/checkpoints", **cfg.checkpoint)
    trainer = pl.Trainer(
        accelerator="auto",
        devices=1,
        logger=CSVLogger(output_dir, name="metrics", version=""),
        callbacks=[checkpoint],
        **cfg.trainer,
    )
    trainer.fit(lit_model, train_loader, val_loader)

    logger.info("Best mIoU: %.4f", checkpoint.best_model_score)
    logger.info("Best checkpoint: %s", checkpoint.best_model_path)
