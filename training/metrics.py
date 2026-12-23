import numpy as np


class ConfusionMatrix:
    """Counts, over many photos, which class was predicted for which true class.

    counts[t, p] = number of pixels whose true class is t and predicted class is p.
    The diagonal holds the correct pixels.
    """

    def __init__(self, num_classes):
        self.num_classes = num_classes
        self.counts = np.zeros((num_classes, num_classes), dtype=np.int64)

    def add(self, predicted, truth, ignore_index=255):
        """Add one photo. Both arrays hold a class number for every pixel."""
        labelled = truth != ignore_index
        predicted = predicted[labelled].astype(np.int64)
        truth = truth[labelled].astype(np.int64)

        # Give every (truth, predicted) pair its own number, count how often each
        # number appears, then put the counts back into a square table.
        pairs = truth * self.num_classes + predicted
        counts = np.bincount(pairs, minlength=self.num_classes**2)
        self.counts += counts.reshape(self.num_classes, self.num_classes)

    def pixel_accuracy(self):
        """Share of the pixels that got the right class."""
        return self.counts.diagonal().sum() / self.counts.sum()

    def mean_iou(self):
        """IoU of each class, averaged over the classes, so small ones count too."""
        correct = self.counts.diagonal()
        true_pixels = self.counts.sum(axis=1)
        predicted_pixels = self.counts.sum(axis=0)

        # The correct pixels are in both sums, so take them out once.
        union = true_pixels + predicted_pixels - correct

        seen = union > 0  # skip classes that never appear
        return (correct[seen] / union[seen]).mean()
