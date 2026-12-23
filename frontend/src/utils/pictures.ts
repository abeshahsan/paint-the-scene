// Small helpers that work on pictures with a canvas

export function loadImage(src: string): Promise<HTMLImageElement> {
	return new Promise((resolve, reject) => {
		const img = new Image();
		img.onload = () => resolve(img);
		img.onerror = reject;
		img.src = src;
	});
}

// Read the colour of every pixel: red, green, blue and opacity of each pixel in turn
export async function readPixels(src: string): Promise<ImageData> {
	const img = await loadImage(src);
	const canvas = document.createElement("canvas");
	canvas.width = img.width;
	canvas.height = img.height;
	const ctx = canvas.getContext("2d")!;
	ctx.drawImage(img, 0, 0);
	return ctx.getImageData(0, 0, img.width, img.height);
}

// The colour of one pixel, written like "#06e6e6"
export function colorAt(pixels: ImageData, x: number, y: number): string {
	const i = (y * pixels.width + x) * 4;
	const parts = [pixels.data[i], pixels.data[i + 1], pixels.data[i + 2]];
	return "#" + parts.map((part) => part.toString(16).padStart(2, "0")).join("");
}

// Draws the mask of one class: its colour where the class is, see-through everywhere else
export function drawClassMask(canvas: HTMLCanvasElement, mask: ImageData, color: string) {
	const red = parseInt(color.slice(1, 3), 16);
	const green = parseInt(color.slice(3, 5), 16);
	const blue = parseInt(color.slice(5, 7), 16);

	const classMask = new ImageData(mask.width, mask.height); // starts fully see-through
	for (let i = 0; i < mask.data.length; i += 4) {
		if (mask.data[i] === red && mask.data[i + 1] === green && mask.data[i + 2] === blue) {
			classMask.data[i] = red;
			classMask.data[i + 1] = green;
			classMask.data[i + 2] = blue;
			classMask.data[i + 3] = 255; // solid; the slider sets how strong it looks
		}
	}

	canvas.width = mask.width;
	canvas.height = mask.height;
	canvas.getContext("2d")!.putImageData(classMask, 0, 0);
}

// The photo with the see-through mask on top, as a PNG
export async function drawOverlay(photoUrl: string, maskUrl: string, opacity: number): Promise<string> {
	const [photo, mask] = await Promise.all([loadImage(photoUrl), loadImage(maskUrl)]);
	const canvas = document.createElement("canvas");
	canvas.width = mask.width;
	canvas.height = mask.height;
	const ctx = canvas.getContext("2d")!;
	ctx.drawImage(photo, 0, 0, canvas.width, canvas.height);
	ctx.globalAlpha = opacity;
	ctx.drawImage(mask, 0, 0);
	return canvas.toDataURL("image/png");
}
