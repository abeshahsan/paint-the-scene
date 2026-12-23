import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import clsx from "clsx";
import { ImagePlus, LoaderCircle, X, ZoomIn, ZoomOut } from "lucide-react";
import FileInput from "./FileInput";
import Picture from "./Picture";
import type { Photo, SegmentationResult, SegmentClass } from "../types";
import { colorAt, readPixels } from "../utils/pictures";

interface PictureCardProps {
	photo: Photo | null;
	result: SegmentationResult | null;
	selected: SegmentClass | null;
	maskOpacity: number;
	sideBySide: boolean;
	isBusy: boolean;
	uploadPercent: number;
	error: string | null;
	onPick: (file: File) => void;
	onSelect: (segmentClass: SegmentClass) => void;
	onMaskOpacity: (opacity: number) => void;
	onSideBySide: (sideBySide: boolean) => void;
	onCancel: () => void;
	onCloseError: () => void;
}

// The name shown next to the mouse
interface Label {
	name: string;
	frame: string; // the title of the frame the mouse is on
	x: number;
	y: number;
	onLeft: boolean; // near the right edge, the name goes to the left of the mouse
}

const MAX_ZOOM = 4;

export default function PictureCard(props: PictureCardProps) {
	const { photo, result, selected, maskOpacity, sideBySide, isBusy, uploadPercent, error } = props;
	const [sliderValue, setSliderValue] = useState(maskOpacity); // follows the hand at once
	const sliderTimer = useRef<number | undefined>(undefined);
	const [zoom, setZoom] = useState(1);
	const [position, setPosition] = useState({ x: 0, y: 0 });
	const [label, setLabel] = useState<Label | null>(null);
	const [maskPixels, setMaskPixels] = useState<ImageData | null>(null);
	const dragStart = useRef<{ x: number; y: number } | null>(null); // set while dragging
	const pressedAt = useRef({ x: 0, y: 0 }); // tells a click from a drag
	const picturesRef = useRef<HTMLDivElement>(null);

	// Keep the mask's pixels at hand: their colours tell what is where
	const mask = result?.mask;
	useEffect(() => {
		if (!mask) return;
		let cancelled = false; // set when a newer mask has come
		readPixels(mask).then((pixels) => {
			if (!cancelled) setMaskPixels(pixels);
		});
		return () => {
			cancelled = true;
		};
	}, [mask]);

	// Debounce: the pictures change once the slider has rested for a moment, not on every small step
	const handleSlider = (value: number) => {
		setSliderValue(value);
		clearTimeout(sliderTimer.current);
		sliderTimer.current = window.setTimeout(() => props.onMaskOpacity(value), 100);
	};

	const changeZoom = (step: number) => {
		const newZoom = Math.min(MAX_ZOOM, Math.max(1, zoom + step));
		setZoom(newZoom);
		if (newZoom < zoom) setPosition({ x: 0, y: 0 }); // back to the middle, so the photo never gets lost
	};

	// Ctrl + wheel zooms. The wheel alone scrolls the page, as everywhere else.
	useEffect(() => {
		const pictures = picturesRef.current!;
		const handleWheel = (e: WheelEvent) => {
			if (!e.ctrlKey || !photo) return;
			e.preventDefault(); // otherwise the browser zooms the whole page
			changeZoom(e.deltaY < 0 ? 0.25 : -0.25);
		};
		pictures.addEventListener("wheel", handleWheel, { passive: false });
		return () => pictures.removeEventListener("wheel", handleWheel);
	});

	// What is under the mouse: find the pixel of the mask, then the class with that colour
	const findClass = (e: React.PointerEvent): SegmentClass | null => {
		if (!result || !maskPixels) return null;
		// The frame's first child holds the picture; it grows and moves with the zoom
		const box = e.currentTarget.firstElementChild!.getBoundingClientRect();
		// The picture fits inside that box, in its middle
		const scale = Math.min(box.width / maskPixels.width, box.height / maskPixels.height);
		const left = box.left + (box.width - maskPixels.width * scale) / 2;
		const top = box.top + (box.height - maskPixels.height * scale) / 2;
		const column = Math.floor((e.clientX - left) / scale);
		const row = Math.floor((e.clientY - top) / scale);
		if (column < 0 || row < 0 || column >= maskPixels.width || row >= maskPixels.height) return null;
		const color = colorAt(maskPixels, column, row);
		return result.classes.find((c) => c.color === color) ?? null;
	};

	const handlePointerDown = (e: React.PointerEvent) => {
		pressedAt.current = { x: e.clientX, y: e.clientY };
		if (zoom === 1) return; // the whole photo is in view, nothing to drag
		e.currentTarget.setPointerCapture(e.pointerId); // keeps the drag going outside the frame
		dragStart.current = { x: e.clientX - position.x, y: e.clientY - position.y };
		setLabel(null);
	};

	const handlePointerMove = (e: React.PointerEvent, frame: string) => {
		const start = dragStart.current;
		if (start) {
			// The photo can move as far as the zoom made it larger than its frame
			const mostX = (e.currentTarget.clientWidth * (zoom - 1)) / 2;
			const mostY = (e.currentTarget.clientHeight * (zoom - 1)) / 2;
			setPosition({
				x: Math.min(mostX, Math.max(-mostX, e.clientX - start.x)),
				y: Math.min(mostY, Math.max(-mostY, e.clientY - start.y)),
			});
		} else if (e.pointerType === "mouse") {
			const found = findClass(e);
			const box = e.currentTarget.getBoundingClientRect();
			const x = e.clientX - box.left;
			setLabel(found && { name: found.name, frame, x, y: e.clientY - box.top, onLeft: x > box.width / 2 });
		}
	};

	const handlePointerUp = (e: React.PointerEvent) => {
		dragStart.current = null;
		const distance = Math.abs(e.clientX - pressedAt.current.x) + Math.abs(e.clientY - pressedAt.current.y);
		const found = distance < 5 ? findClass(e) : null; // a drag selects nothing
		if (found) props.onSelect(found);
	};

	// A title with a picture under it. Both frames get the same zoom and position, so the pictures move together.
	const frame = (title: string, picture: ReactNode, className?: string) => (
		<div className={clsx("flex-1 min-w-0 flex flex-col", className)}>
			<h2 className='mb-1.5 text-sm font-medium text-stone-700'>{title}</h2>
			<div
				className={clsx(
					"relative flex-1 overflow-hidden rounded-lg bg-stone-100 select-none",
					zoom > 1 ? "cursor-move touch-none" : result && "cursor-pointer"
				)}
				onPointerDown={handlePointerDown}
				onPointerMove={(e) => handlePointerMove(e, title)}
				onPointerUp={handlePointerUp}
				onPointerCancel={() => (dragStart.current = null)}
				onPointerLeave={() => setLabel(null)}
			>
				<div
					className='absolute inset-0'
					style={{ transform: `translate(${position.x}px, ${position.y}px) scale(${zoom})` }}
				>
					{picture}
				</div>
				{label?.frame === title && (
					<span
						className='absolute px-2 py-1 rounded-md bg-stone-900 text-white text-sm whitespace-nowrap pointer-events-none first-letter:uppercase'
						style={{
							left: label.x + (label.onLeft ? -10 : 10),
							top: Math.max(4, label.y - 34),
							transform: label.onLeft ? "translateX(-100%)" : undefined,
						}}
					>
						{label.name}
					</span>
				)}
			</div>
		</div>
	);

	return (
		<section
			aria-label='Pictures'
			className='flex flex-col h-[27rem] md:h-[34rem] lg:h-full bg-white rounded-xl border border-stone-200 shadow-xs overflow-hidden'
		>
			{/* How to look at the pictures. The mask slider waits for a result. */}
			{photo && (
				<div className='h-13 shrink-0 px-3 flex items-center border-b border-stone-200 text-[0.9375rem] text-stone-700'>
					<label className={clsx("flex items-center gap-3", !result && "opacity-50")}>
						Mask
						<input
							type='range'
							min='0'
							max='1'
							step='0.05'
							value={sliderValue}
							disabled={!result}
							onChange={(e) => handleSlider(Number(e.target.value))}
							className='h-10 w-28 sm:w-40 accent-teal-700 cursor-pointer disabled:cursor-default'
						/>
						<span className='w-10 tabular-nums'>{Math.round(sliderValue * 100)}%</span>
					</label>
					<label className='max-md:hidden ml-6 h-10 flex items-center gap-2 cursor-pointer'>
						<input
							type='checkbox'
							checked={sideBySide}
							onChange={(e) => props.onSideBySide(e.target.checked)}
							className='w-4.5 h-4.5 accent-teal-700 cursor-pointer'
						/>
						Side by side
					</label>
					<div className='ml-auto -mr-2 flex items-center'>
						<ZoomButton label='Zoom out' onClick={() => changeZoom(-0.5)} disabled={zoom === 1}>
							<ZoomOut className='w-5 h-5' />
						</ZoomButton>
						<span className='w-12 text-center tabular-nums'>{Math.round(zoom * 100)}%</span>
						<ZoomButton label='Zoom in' onClick={() => changeZoom(0.5)} disabled={zoom === MAX_ZOOM}>
							<ZoomIn className='w-5 h-5' />
						</ZoomButton>
					</div>
				</div>
			)}

			<div ref={picturesRef} className='relative flex-1 min-h-0 flex gap-3 p-3'>
				{photo ? <h1 className='sr-only'>Your photo</h1> : <DropArea onPick={props.onPick} />}

				{/* On a phone there is room for one picture only */}
				{photo &&
					(sideBySide || !result) &&
					frame("Original", <Picture photoUrl={photo.url} />, result ? "max-md:hidden" : "")}
				{photo &&
					sideBySide &&
					!result &&
					frame(
						"Result",
						<p className='h-full flex items-center justify-center text-stone-600'>Press Process to see the result</p>,
						"max-md:hidden"
					)}
				{photo &&
					result &&
					frame(
						`Result, ${result.model} model`,
						<Picture
							photoUrl={photo.url}
							mask={result.mask}
							maskOpacity={maskOpacity}
							maskPixels={maskPixels}
							onlyColor={selected?.color}
						/>
					)}

				{isBusy && (
					<div className='appear-late absolute inset-0 flex items-center justify-center bg-white/70'>
						<div role='status' className='px-8 py-5 rounded-xl bg-white shadow-lg text-center'>
							<LoaderCircle className='w-7 h-7 mx-auto mb-2 text-teal-700 animate-spin' />
							<p className='font-semibold tabular-nums'>
								{uploadPercent < 100 ? `Uploading the photo, ${uploadPercent}%` : "Finding what's in the photo"}
							</p>
							<p className='text-sm text-stone-600'>
								The first time with a model can take minutes, while it downloads.
							</p>
							<button
								onClick={props.onCancel}
								className='mt-3 px-4 py-1.5 rounded-lg border border-stone-300 text-sm font-medium hover:bg-stone-100'
							>
								Cancel
							</button>
						</div>
					</div>
				)}

				{error && (
					<div
						role='alert'
						className='absolute top-3 inset-x-3 flex items-center gap-3 pl-4 pr-2 py-1.5 rounded-lg border border-rose-300 bg-rose-50 text-rose-900'
					>
						<p className='flex-1'>{error}</p>
						<button onClick={props.onCloseError} aria-label='Close message' className='p-2 rounded-md hover:bg-rose-100'>
							<X className='w-4 h-4' />
						</button>
					</div>
				)}
			</div>

			{/* Which photo this is */}
			{photo && (
				<div className='h-13 shrink-0 px-3 flex items-center gap-3 border-t border-stone-200 text-[0.9375rem]'>
					<div
						className={clsx(
							"relative px-3 py-1.5 rounded-lg border border-stone-400 text-sm font-medium hover:bg-stone-100",
							"has-focus-visible:outline-2 outline-offset-2 outline-teal-600"
						)}
					>
						Change
						<FileInput onPick={props.onPick} disabled={isBusy} />
					</div>
					<p className='min-w-0 truncate font-medium' title={photo.file.name}>
						{photo.file.name}
					</p>
				</div>
			)}
		</section>
	);
}

interface ZoomButtonProps {
	label: string;
	onClick: () => void;
	disabled: boolean;
	children: ReactNode;
}

function ZoomButton({ label, onClick, disabled, children }: ZoomButtonProps) {
	return (
		<button
			onClick={onClick}
			disabled={disabled}
			aria-label={label}
			title={`${label} (or Ctrl + wheel)`}
			className='p-2.5 rounded-lg hover:bg-stone-100 disabled:bg-white disabled:text-stone-400'
		>
			{children}
		</button>
	);
}

function DropArea({ onPick }: { onPick: (file: File) => void }) {
	const [isOver, setIsOver] = useState(false); // a file is being dragged over the area

	return (
		<div
			onDragOver={() => setIsOver(true)}
			onDragLeave={() => setIsOver(false)}
			onDrop={() => setIsOver(false)}
			className={clsx(
				"group relative flex-1 flex flex-col items-center justify-center px-4 rounded-lg border-2 border-dashed text-center transition-colors has-focus-visible:border-teal-700",
				isOver ? "border-teal-700 bg-teal-50" : "border-stone-400 hover:border-teal-700"
			)}
		>
			<h1 className='text-2xl font-semibold'>See what's in a photo</h1>
			<p className='mt-1 text-stone-600'>Sky, road, people, furniture and more, each in its own colour.</p>
			{/* Looks like a button; the invisible file input over the whole area does the work */}
			<span className='mt-5 flex items-center gap-2 px-5 py-2.5 rounded-lg bg-teal-700 group-hover:bg-teal-800 text-white font-medium transition-colors'>
				<ImagePlus className='w-5 h-5' />
				Choose a photo
			</span>
			<p className='mt-3 text-sm text-stone-600'>or drop it here. JPG or PNG, up to 10 MB</p>
			<FileInput onPick={onPick} />
		</div>
	);
}
