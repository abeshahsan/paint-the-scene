"""Train SegFormer on ADE20K. The settings are in configs/train.yaml.

Run from the project folder:
    python -m scripts.train
    python -m scripts.train trainer.max_epochs=2 trainer.limit_val_batches=50
"""

import logging

import hydra
from hydra.core.hydra_config import HydraConfig
from omegaconf import DictConfig

from training.engine import run_training
from utils.constants import PROJECT_ROOT


@hydra.main(
    config_path=f"{PROJECT_ROOT}/configs", config_name="train", version_base=None
)
def main(cfg: DictConfig) -> None:
    # Hydra makes a new folder for every run and saves the log and settings there.
    output_dir = HydraConfig.get().runtime.output_dir
    logging.getLogger(__name__).info("Results go to %s", output_dir)
    run_training(cfg, output_dir)


if __name__ == "__main__":
    main()
