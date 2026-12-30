# Paint the Scene

A web app that names every pixel of a photo: sky, road, person, chair and so on, 150 classes in all (semantic segmentation). It runs on your own computer.

![The photo, the result with every class in its own colour, and the list of what is in it](images/result.png)

- Three models to choose from, from fast to accurate.
- The photo and the result side by side, or the result alone. A slider sets how strongly the mask covers the photo.
- A list of what is in the photo, with the share of each class. Select one, or click it in the picture, to colour only that.
- The photo with its mask, the mask alone and the list of classes can be downloaded.

## Run it

You need Python 3.12 and Node 20.19 or newer. An NVIDIA GPU makes it faster but isn't required.

```
git clone https://github.com/abeshahsan/paint-the-scene.git
cd paint-the-scene
pip install -r requirements.txt

cd frontend
npm ci
npm run build
cd ..

python -m uvicorn api.main:app
```

Then open http://127.0.0.1:8000. Installing downloads about 2 GB, mostly PyTorch. Each model is downloaded the first time you use it, about 1.2 GB for all three.

### Faster on an NVIDIA GPU (optional)

```
pip install -r requirements-fast.txt
python -m scripts.build_models
```

This builds TensorRT files for the Fast and Balanced models, in a few minutes. The app uses them if they work and PyTorch if not; its log shows which one. A file only fits the kind of GPU it was built on, so run the second command again after changing the GPU.

## The three models

| Option | Model | mIoU | mIoU, published | Pixels right | Time, PyTorch | Time, TensorRT |
|---|---|---|---|---|---|---|
| Fast | SegFormer-B1 | 42.2% | 41.0% | 80.0% | 33 ms | 21 ms |
| Balanced | DeepLabV3+ ResNet-101 | 45.8% | 45.5% | 81.8% | 71 ms | 34 ms |
| Accurate | Mask2Former Swin-Large | 56.1% | 56.1% | 85.2% | 216 ms | not used |

The scores are measured on all 2000 validation photos of ADE20K and are the same with PyTorch and TensorRT. The time per photo (683 x 512 or similar) is the median of 100 of them on an RTX 4050 Laptop GPU, resizing included.

mIoU counts every class the same, so rare classes weigh as much as wall or sky. That makes it much lower than the share of pixels that are right.

The app uses published weights: nothing was trained for these scores. To measure them again, unpack [ADE20K](https://data.csail.mit.edu/places/ADEchallenge/ADEChallengeData2016.zip) into `data/ade20k/` and run:

```
python -m scripts.eval
```

## How it works

1. The page sends the photo and the chosen model to the server (`frontend/`, `api/main.py`).
2. The server turns the photo upright and resizes it, keeping its shape (`inference/predictor.py`).
3. The model gives every position a score for each of the 150 classes (`models/`). SegFormer and Mask2Former come from Hugging Face Transformers. DeepLabV3+ is written in this repo and loads the weights published by OpenMMLab.
4. The scores are enlarged first and the best class is picked after that, so the edges come out smooth.
5. The class numbers become colours and a list of what is in the photo (`inference/visualize.py`).

## Training code

`training/`, `datasets/`, `configs/` and `scripts/train.py` hold a training pipeline for SegFormer, written with PyTorch Lightning and Hydra. With ADE20K unpacked as above:

```
pip install -r requirements-training.txt
python -m scripts.train
```

The settings are in `configs/train.yaml`. Each run saves its log, scores and best checkpoints in `logs/`.

A full training run hasn't been done, for lack of computing power, and the app doesn't use this code. A short test shows that it learns: SegFormer-B0 on 2,000 of the 20,210 training photos, 6 rounds, 13 minutes on an RTX 4050 Laptop. On 200 validation photos the loss fell from 1.63 after the first round to 1.23, and mIoU rose from 7.7% to 13.8%.

## Licence

The code is under the [MIT licence](LICENSE). The model weights are not part of this repo and have their own licences; those of SegFormer and Mask2Former allow non-commercial use only.
