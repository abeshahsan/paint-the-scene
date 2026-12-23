"""DeepLabV3+ with a ResNet-101 backbone.

The photo goes through three parts:
1. ResNet-101 (the backbone) finds features: small in size, rich in meaning.
2. ASPP looks at those features at several distances at once.
3. The decoder adds early, detailed features back, to sharpen the edges.

The trained weights come from OpenMMLab. The layers here (self.conv, self.bn,
self.aspp_modules...) have the same names as in the weights file, so the file
can be loaded directly.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

WEIGHTS_URL = (
    "https://download.openmmlab.com/mmsegmentation/v0.5/deeplabv3plus/"
    "deeplabv3plus_r101-d8_512x512_160k_ade20k/"
    "deeplabv3plus_r101-d8_512x512_160k_ade20k_20200615_123232-38ed86bb.pth"
)


def resize(x, size):
    return F.interpolate(x, size=size, mode="bilinear", align_corners=False)


# ---------- Small building blocks ----------


class ConvBlock(nn.Module):
    """Convolution, batch norm, ReLU."""

    def __init__(self, in_channels, out_channels, kernel_size, dilation=1, groups=1):
        super().__init__()
        # This padding keeps the height and width the same
        padding = dilation * (kernel_size // 2)
        self.conv = nn.Conv2d(
            in_channels,
            out_channels,
            kernel_size,
            padding=padding,
            dilation=dilation,
            groups=groups,
            bias=False,
        )
        self.bn = nn.BatchNorm2d(out_channels)

    def forward(self, x):
        return F.relu(self.bn(self.conv(x)))


class SeparableConv(nn.Module):
    """A 3x3 convolution split into two cheaper steps."""

    def __init__(self, in_channels, out_channels, dilation=1):
        super().__init__()
        # Step 1: look around each pixel, every channel on its own
        self.depthwise_conv = ConvBlock(
            in_channels, in_channels, 3, dilation=dilation, groups=in_channels
        )
        # Step 2: mix the channels, one pixel at a time
        self.pointwise_conv = ConvBlock(in_channels, out_channels, 1)

    def forward(self, x):
        return self.pointwise_conv(self.depthwise_conv(x))


# ---------- Part 1: ResNet-101 ----------


class Bottleneck(nn.Module):
    """The ResNet block: shrink the channels, 3x3 convolution, grow them back."""

    def __init__(self, in_channels, channels, stride=1, dilation=1):
        super().__init__()
        out_channels = channels * 4

        self.conv1 = nn.Conv2d(in_channels, channels, 1, bias=False)
        self.bn1 = nn.BatchNorm2d(channels)
        self.conv2 = nn.Conv2d(
            channels,
            channels,
            3,
            stride=stride,
            padding=dilation,
            dilation=dilation,
            bias=False,
        )
        self.bn2 = nn.BatchNorm2d(channels)
        self.conv3 = nn.Conv2d(channels, out_channels, 1, bias=False)
        self.bn3 = nn.BatchNorm2d(out_channels)

        # The input is added to the output, so both need the same shape
        self.downsample = None
        if in_channels != out_channels or stride != 1:
            self.downsample = nn.Sequential(
                nn.Conv2d(in_channels, out_channels, 1, stride=stride, bias=False),
                nn.BatchNorm2d(out_channels),
            )

    def forward(self, x):
        out = F.relu(self.bn1(self.conv1(x)))
        out = F.relu(self.bn2(self.conv2(out)))
        out = self.bn3(self.conv3(out))

        if self.downsample is not None:
            x = self.downsample(x)
        return F.relu(out + x)  # the skip connection


def make_layer(in_channels, channels, blocks, stride, first_dilation, dilation):
    """Several Bottleneck blocks in a row. Only the first one can shrink the size."""
    layers = [Bottleneck(in_channels, channels, stride, first_dilation)]
    for _ in range(blocks - 1):
        layers.append(Bottleneck(channels * 4, channels, 1, dilation))
    return nn.Sequential(*layers)


class ResNet101(nn.Module):
    def __init__(self):
        super().__init__()
        # The first layers: three 3x3 convolutions, the first one halves the size
        self.stem = nn.Sequential(
            nn.Conv2d(3, 32, 3, stride=2, padding=1, bias=False),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.Conv2d(32, 32, 3, padding=1, bias=False),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.Conv2d(32, 64, 3, padding=1, bias=False),
            nn.BatchNorm2d(64),
            nn.ReLU(),
        )
        self.maxpool = nn.MaxPool2d(3, stride=2, padding=1)

        # A normal ResNet also halves the size in layer3 and layer4. Here they
        # keep the size and use dilation instead: they see just as far, and the
        # features stay at 1/8 of the photo instead of 1/32.
        self.layer1 = make_layer(64, 64, 3, stride=1, first_dilation=1, dilation=1)
        self.layer2 = make_layer(256, 128, 4, stride=2, first_dilation=1, dilation=1)
        self.layer3 = make_layer(512, 256, 23, stride=1, first_dilation=1, dilation=2)
        self.layer4 = make_layer(1024, 512, 3, stride=1, first_dilation=2, dilation=4)

    def forward(self, x):
        x = self.maxpool(self.stem(x))
        early = self.layer1(x)  # 256 channels, 1/4 of the size: detailed
        x = self.layer2(early)
        x = self.layer3(x)
        deep = self.layer4(x)  # 2048 channels, 1/8 of the size: meaningful
        return early, deep


# ---------- Parts 2 and 3: ASPP and decoder ----------


class DecodeHead(nn.Module):
    def __init__(self, num_classes):
        super().__init__()
        # ASPP: the same features seen at four distances...
        self.aspp_modules = nn.ModuleList(
            [
                ConvBlock(2048, 512, 1),
                SeparableConv(2048, 512, dilation=12),
                SeparableConv(2048, 512, dilation=24),
                SeparableConv(2048, 512, dilation=36),
            ]
        )
        # ...and once as the average of the whole photo
        self.image_pool = nn.Sequential(
            nn.AdaptiveAvgPool2d(1),
            ConvBlock(2048, 512, 1),
        )
        # Mixes the five results into one
        self.bottleneck = ConvBlock(5 * 512, 512, 3)

        # Decoder: fewer channels for the early features, then mix both
        self.c1_bottleneck = ConvBlock(256, 48, 1)
        self.sep_bottleneck = nn.Sequential(
            SeparableConv(512 + 48, 512),
            SeparableConv(512, 512),
        )
        # One score per class for every position
        self.conv_seg = nn.Conv2d(512, num_classes, 1)

    def forward(self, early, deep):
        # ASPP
        results = [resize(self.image_pool(deep), deep.shape[2:])]
        for module in self.aspp_modules:
            results.append(module(deep))
        x = self.bottleneck(torch.cat(results, dim=1))

        # Decoder: enlarge to the size of the early features and join them
        x = resize(x, early.shape[2:])
        x = torch.cat([x, self.c1_bottleneck(early)], dim=1)
        x = self.sep_bottleneck(x)
        return self.conv_seg(x)


class DeepLabV3Plus(nn.Module):
    def __init__(self, num_classes=150):
        super().__init__()
        self.backbone = ResNet101()
        self.decode_head = DecodeHead(num_classes)

    def forward(self, x):
        early, deep = self.backbone(x)
        return self.decode_head(early, deep)


# ---------- What the app uses, same shape as the other models ----------


class DeepLabV3PlusModel:
    # This model was trained with a shorter side of 512 pixels.
    short_side = 512

    def __init__(self, device):
        self.device = device
        self.model = DeepLabV3Plus()

        # Downloaded the first time, then kept on the disk
        checkpoint = torch.hub.load_state_dict_from_url(
            WEIGHTS_URL, map_location="cpu", check_hash=True, weights_only=True
        )
        weights = {}
        for name, value in checkpoint["state_dict"].items():
            # The auxiliary head only helped during training, we don't need it
            if not name.startswith("auxiliary_head"):
                weights[name] = value

        # Stops with an error if any weight is missing or left over
        self.model.load_state_dict(weights, strict=True)
        self.model.to(device)
        self.model.eval()  # inference mode: batch norm uses its saved averages

    def get_scores(self, pixels):
        """Return one score per class for every position: (1, 150, height, width)."""
        return self.model(pixels)
