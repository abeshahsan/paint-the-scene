import { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import PageTitle from "../components/PageTitle";
import PictureCard from "../components/PictureCard";
import SidePanel from "../components/SidePanel";
import type { Photo, SegmentationResult, SegmentClass } from "../types";
import { findFileProblem, segmentImage } from "../services/api";

export default function HomePage() {
	const { key } = useLocation(); // changes with every click on Home, which then starts fresh
	return <Workspace key={key} />;
}

function Workspace() {
	const [photo, setPhoto] = useState<Photo | null>(null);
	const [model, setModel] = useState("fast");
	const [result, setResult] = useState<SegmentationResult | null>(null);
	const [isBusy, setIsBusy] = useState(false);
	const [uploadPercent, setUploadPercent] = useState(0);
	const [error, setError] = useState<string | null>(null);
	const [selectedName, setSelectedName] = useState<string | null>(null);
	const [maskOpacity, setMaskOpacity] = useState(0.65);
	const [sideBySide, setSideBySide] = useState(false);
	const requestRef = useRef<AbortController | null>(null); // the running request, for Cancel

	// Kept by name, so the same thing stays selected when another model runs
	const selected = result?.classes.find((c) => c.name === selectedName) ?? null;

	const handlePick = (file: File) => {
		if (isBusy) return;
		const problem = findFileProblem(file);
		setError(problem);
		if (problem) return;
		if (photo) URL.revokeObjectURL(photo.url); // free the old photo's memory
		setPhoto({ file, url: URL.createObjectURL(file) });
		setResult(null);
		setSelectedName(null);
	};

	const handleProcess = async () => {
		if (!photo) return;
		const request = new AbortController();
		requestRef.current = request;
		setError(null);
		setUploadPercent(0);
		setIsBusy(true);
		try {
			const newResult = await segmentImage(photo.file, model, request.signal, setUploadPercent);
			if (request.signal.aborted) return;
			setResult(newResult);
		} catch (err) {
			if (request.signal.aborted) return; // cancelled, not an error
			setError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
		}
		setIsBusy(false);
	};

	const handleCancel = () => {
		requestRef.current?.abort();
		setIsBusy(false);
	};

	// Escape cancels, like the button
	useEffect(() => {
		if (!isBusy) return;
		const handleKey = (e: KeyboardEvent) => {
			if (e.key === "Escape") handleCancel();
		};
		window.addEventListener("keydown", handleKey);
		return () => window.removeEventListener("keydown", handleKey);
	}, [isBusy]);

	const handleSelect = (segmentClass: SegmentClass) => {
		setSelectedName(segmentClass.name === selectedName ? null : segmentClass.name);
	};

	return (
		// On a laptop the two cards fill the window below the header (3.5rem and its line)
		<main
			className='max-w-400 mx-auto p-4 grid gap-4 lg:grid-cols-[1fr_18rem] lg:grid-rows-[minmax(0,1fr)] lg:h-[calc(100dvh-3.5rem-1px)] lg:min-h-[30rem]'
			onDragOver={(e) => e.preventDefault()}
			onDrop={(e) => {
				e.preventDefault(); // otherwise the browser opens the photo itself
				const file = e.dataTransfer.files[0];
				if (file) handlePick(file);
			}}
		>
			<PageTitle title="See what's in a photo" />
			<PictureCard
				key={photo?.url} // a new photo starts without zoom
				photo={photo}
				result={result}
				selected={selected}
				maskOpacity={maskOpacity}
				sideBySide={sideBySide}
				isBusy={isBusy}
				uploadPercent={uploadPercent}
				error={error}
				onPick={handlePick}
				onSelect={handleSelect}
				onMaskOpacity={setMaskOpacity}
				onSideBySide={setSideBySide}
				onCancel={handleCancel}
				onCloseError={() => setError(null)}
			/>
			<SidePanel
				photo={photo}
				model={model}
				result={result}
				selected={selected}
				maskOpacity={maskOpacity}
				isBusy={isBusy}
				onModel={setModel}
				onProcess={handleProcess}
				onSelect={handleSelect}
			/>
		</main>
	);
}
