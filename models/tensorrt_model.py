import tensorrt
import torch


class TensorRTModel:
    """Runs a model from a TensorRT file, which is built for one kind of GPU."""

    def __init__(self, path, short_side):
        self.short_side = short_side
        self.device = "cuda"
        torch.cuda.init()  # TensorRT needs a GPU that is already set up

        logger = tensorrt.Logger(tensorrt.Logger.ERROR)
        self.runtime = tensorrt.Runtime(logger)
        self.engine = self.runtime.deserialize_cuda_engine(path.read_bytes())
        if self.engine is None:
            raise RuntimeError("the file is damaged, or built for another GPU or TensorRT version")
        self.context = self.engine.create_execution_context()

    def get_scores(self, pixels):
        """Return one score per class for every position: (1, 150, height, width)."""
        pixels = pixels.half().contiguous()  # 16-bit numbers, in one piece of memory
        self.context.set_input_shape("pixels", tuple(pixels.shape))

        # TensorRT doesn't make the output itself. We give it the memory addresses:
        # read the photo here, write the scores there.
        shape = tuple(self.context.get_tensor_shape("scores"))
        scores = torch.empty(shape, dtype=torch.float16, device=self.device)
        self.context.set_tensor_address("pixels", pixels.data_ptr())
        self.context.set_tensor_address("scores", scores.data_ptr())

        # Use PyTorch's queue of GPU work, so the next step waits for this one.
        queue = torch.cuda.current_stream().cuda_stream
        if not self.context.execute_async_v3(queue):
            raise RuntimeError("TensorRT failed on this photo")
        return scores
