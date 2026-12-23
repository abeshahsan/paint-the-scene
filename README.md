# Paint the Scene

```
pip install -r requirements.txt
```

## The three models

Measured on all 2000 validation photos of ADE20K, which has 150 classes. The time per photo (683 x 512 or similar) is the median of 100 of them on an RTX 4050 Laptop GPU, resizing included.

| Option | Model | mIoU | mIoU, published | Pixels right | Time |
|---|---|---|---|---|---|
| Fast | SegFormer-B1 | 42.2% | 41.0% | 80.0% | 38 ms |
| Balanced | DeepLabV3+ ResNet-101 | 45.8% | 45.5% | 81.8% | 120 ms |
| Accurate | Mask2Former Swin-Large | 56.0% | 56.1% | 85.2% | 319 ms |

mIoU counts every class the same, so rare classes weigh as much as wall or sky. That makes it much lower than the share of pixels that are right.

The app uses published weights: nothing was trained for these scores. To measure them again, unpack [ADE20K](https://data.csail.mit.edu/places/ADEchallenge/ADEChallengeData2016.zip) into `data/ade20k/` and run:

```
python -m scripts.eval
```

## Licence

The code is under the [MIT licence](LICENSE). The model weights are not part of this repo and have their own licences; those of SegFormer and Mask2Former allow non-commercial use only.
