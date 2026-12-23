import type { SegmentationResult } from "../types";

const MAX_FILE_MB = 10;

// Sends the form and reports how much of it has been uploaded.
// XMLHttpRequest instead of fetch, because fetch can't tell how far an upload is.
function upload(url: string, form: FormData, signal: AbortSignal, onProgress: (percent: number) => void) {
	return new Promise<{ status: number; text: string }>((resolve, reject) => {
		const request = new XMLHttpRequest();
		request.open("POST", url);
		request.upload.onprogress = (e) => onProgress(Math.round((e.loaded / e.total) * 100));
		request.onload = () => resolve({ status: request.status, text: request.responseText });
		request.onerror = () => reject(new Error("The connection failed. Check that the server is running and try again."));
		request.onabort = () => reject(new Error("Cancelled."));
		signal.addEventListener("abort", () => request.abort());
		request.send(form);
	});
}

function readJson(text: string) {
	try {
		return JSON.parse(text);
	} catch {
		return null; // not from our server, or cut off on the way
	}
}

export async function segmentImage(
	file: File,
	model: string,
	signal: AbortSignal, // lets the page cancel the request
	onProgress: (percent: number) => void // how much of the photo is uploaded
): Promise<SegmentationResult> {
	const formData = new FormData();
	formData.append("image", file);

	const { status, text } = await upload(`/api/segment?model=${model}`, formData, signal, onProgress);
	const data = readJson(text);

	if (status !== 200 || !data) {
		// The server explains what went wrong in "detail"
		throw new Error(typeof data?.detail === "string" ? data.detail : `The server failed (error ${status}).`);
	}

	return {
		mask: `data:image/png;base64,${data.mask}`,
		width: data.width,
		height: data.height,
		classes: data.classes,
		model: data.model,
		imageName: file.name,
	};
}

// Returns what is wrong with the file, or null if it can be used
export function findFileProblem(file: File): string | null {
	if (file.type !== "image/jpeg" && file.type !== "image/png") {
		return "This file isn't a JPG or PNG photo.";
	}
	if (file.size > MAX_FILE_MB * 1024 * 1024) {
		const megabytes = (file.size / (1024 * 1024)).toFixed(1);
		return `This photo is ${megabytes} MB. The limit is ${MAX_FILE_MB} MB.`;
	}
	return null;
}
