import base64
import io
import logging
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps

from inference.predictor import enlarge_classes, pick_classes, prepare_image
from inference.visualize import color_mask, find_classes
from utils.constants import PROJECT_ROOT
from utils.model_utils import MODEL_TYPES, get_model

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

DIST_DIR = Path(PROJECT_ROOT) / "frontend" / "dist"
INDEX = DIST_DIR / "index.html"
NOT_BUILT = "The web page is not built yet. Run 'npm install' and 'npm run build' in the frontend folder, then start the server again."

MAX_FILE_MB = 10
MAX_MEGAPIXELS = 50  # a small file can still unpack into a huge photo

# Only one photo is on the GPU at a time, the others wait for their turn. Two at
# once could fill its memory, or load the same model twice.
model_lock = Lock()

app = FastAPI()

# Serve static assets
if INDEX.exists():
    app.mount("/assets", StaticFiles(directory=DIST_DIR / "assets"), name="assets")
else:
    logger.warning(NOT_BUILT)


@app.get("/favicon.svg")
def favicon():
    return FileResponse(DIST_DIR / "favicon.svg")


def read_photo(upload):
    """Open the uploaded file as an upright RGB photo, or explain what is wrong."""
    if upload.size > MAX_FILE_MB * 1024 * 1024:
        raise HTTPException(413, f"The file is larger than {MAX_FILE_MB} MB.")

    try:
        # This reads only the start of the file: its format and size in pixels.
        photo = Image.open(upload.file, formats=["JPEG", "PNG"])
    except Exception:
        raise HTTPException(400, "This file can't be opened as a JPG or PNG photo.")

    if photo.width * photo.height > MAX_MEGAPIXELS * 1_000_000:
        raise HTTPException(413, f"The photo is larger than {MAX_MEGAPIXELS} megapixels.")

    try:
        # Phones save photos sideways with a "rotate me" note; turn the photo upright.
        return ImageOps.exif_transpose(photo).convert("RGB")
    except Exception:
        raise HTTPException(400, "This photo is damaged and can't be read.")


def image_to_base64(image):
    """Turn a picture into text, so it can be sent inside JSON."""
    buffer = io.BytesIO()
    # Light compression: the same picture, saved faster, in a slightly larger file
    image.save(buffer, format="PNG", compress_level=3)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


# A plain "def", not "async def": FastAPI then runs it in a separate thread, so the
# server keeps answering other requests while the model works.
@app.post("/api/segment")
def segment(image: UploadFile = File(...), model: str = "accurate"):
    """
    Segment a photo with the "fast", "balanced" or "accurate" model.

    Returns JSON with the base64-encoded mask and the classes found in the photo.
    """
    if model not in MODEL_TYPES:
        raise HTTPException(400, f"Unknown model. Use one of: {', '.join(MODEL_TYPES)}.")

    photo = read_photo(image)

    # Find the class of every pixel, then turn the class numbers into colours.
    # Only the GPU part is inside the lock: while one photo is on the GPU, the
    # server can already prepare the next one and finish the one before.
    try:
        pixels = prepare_image(photo, MODEL_TYPES[model].short_side)
        with model_lock:
            classes = pick_classes(get_model(model, pixels), pixels, photo.size)
            full_size = enlarge_classes(classes, photo.size)
        mask = color_mask(full_size)
        # Counted before enlarging: much faster, and the shares are practically the same
        found = find_classes(classes.cpu().numpy())
    except Exception:
        logger.exception("Inference failed")
        raise HTTPException(500, "The model failed on this photo. The server log has the details.")

    return {
        "success": True,
        "mask": image_to_base64(mask),
        "width": photo.width,
        "height": photo.height,
        "classes": found,
        "model": model,
    }


@app.get("/{full_path:path}")
def spa(full_path: str):
    """Serve the web page for all other addresses."""
    if not INDEX.exists():
        return PlainTextResponse(NOT_BUILT, status_code=503)
    return FileResponse(INDEX)
