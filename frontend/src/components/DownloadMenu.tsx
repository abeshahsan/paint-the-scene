import { useEffect, useState } from "react";
import { ChevronUp, Download } from "lucide-react";
import type { Photo, SegmentationResult } from "../types";
import { drawOverlay } from "../utils/pictures";

interface DownloadMenuProps {
	photo: Photo | null;
	result: SegmentationResult | null;
	maskOpacity: number;
}

function saveFile(url: string, fileName: string) {
	const link = document.createElement("a");
	link.href = url;
	link.download = fileName;
	link.click();
}

export default function DownloadMenu({ photo, result, maskOpacity }: DownloadMenuProps) {
	const [open, setOpen] = useState(false);

	useEffect(() => {
		if (!open) return;
		const handleKey = (e: KeyboardEvent) => {
			if (e.key === "Escape") setOpen(false);
		};
		window.addEventListener("keydown", handleKey);
		return () => window.removeEventListener("keydown", handleKey);
	}, [open]);

	const save = async (kind: string) => {
		setOpen(false);
		if (!photo || !result) return;
		const name = photo.file.name.replace(/\.[^/.]+$/, ""); // without .jpg or .png
		if (kind === "overlay") {
			saveFile(await drawOverlay(photo.url, result.mask, maskOpacity), `${name}_overlay.png`);
		} else if (kind === "mask") {
			saveFile(result.mask, `${name}_mask.png`);
		} else {
			const { width, height, model, classes } = result;
			const json = JSON.stringify({ image: photo.file.name, width, height, model, classes }, null, 2);
			saveFile(`data:application/json;charset=utf-8,${encodeURIComponent(json)}`, `${name}_classes.json`);
		}
	};

	const options = [
		{ kind: "overlay", label: "Photo with mask (PNG)" },
		{ kind: "mask", label: "Mask only (PNG)" },
		{ kind: "classes", label: "List (JSON)" },
	];

	return (
		<div className='relative mt-3'>
			<button
				onClick={() => setOpen(!open)}
				disabled={!result}
				aria-expanded={open}
				className='w-full flex items-center justify-center gap-2 py-2.5 rounded-lg border border-stone-400 font-medium hover:bg-stone-100 disabled:bg-white disabled:border-stone-200 disabled:text-stone-500'
			>
				<Download className='w-4 h-4' />
				Download
				<ChevronUp className='w-4 h-4' />
			</button>

			{open && (
				<>
					{/* Covers the page, so a click anywhere else closes the menu */}
					<div className='fixed inset-0 z-10' onClick={() => setOpen(false)} />
					<ul className='absolute bottom-full inset-x-0 z-20 mb-1 py-1 bg-white rounded-lg border border-stone-200 shadow-lg'>
						{options.map((option) => (
							<li key={option.kind}>
								<button
									onClick={() => save(option.kind)}
									className='w-full px-4 py-2.5 text-left hover:bg-stone-100 -outline-offset-2'
								>
									{option.label}
								</button>
							</li>
						))}
					</ul>
				</>
			)}
		</div>
	);
}
