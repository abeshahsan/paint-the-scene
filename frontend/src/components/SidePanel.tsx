import { useEffect, useRef } from "react";
import clsx from "clsx";
import DownloadMenu from "./DownloadMenu";
import type { Photo, SegmentationResult, SegmentClass } from "../types";

interface SidePanelProps {
	photo: Photo | null;
	model: string;
	result: SegmentationResult | null;
	selected: SegmentClass | null;
	maskOpacity: number;
	isBusy: boolean;
	onModel: (model: string) => void;
	onProcess: () => void;
	onSelect: (segmentClass: SegmentClass) => void;
}

const MODELS = [
	{ id: "fast", name: "Fast", description: "Quickest, with rougher edges." },
	{ id: "balanced", name: "Balanced", description: "Cleaner shapes, still quick." },
	{ id: "accurate", name: "Accurate", description: "Best result, slowest." },
];

function formatPercent(percent: number): string {
	return percent < 0.1 ? "<0.1%" : `${percent.toFixed(1)}%`;
}

// The whole task, from top to bottom: model, process, what was found, download
export default function SidePanel(props: SidePanelProps) {
	const { photo, model, result, selected, isBusy } = props;
	const listRef = useRef<HTMLUListElement>(null);

	// Nothing to do without a photo, or when this photo is done with this model
	const canProcess = photo !== null && !isBusy && result?.model !== model;

	// A class picked in the picture can be outside the visible part of the list: scroll the list to it
	useEffect(() => {
		const list = listRef.current;
		const row = list?.querySelector<HTMLElement>("[aria-pressed=true]");
		if (!list || !row) return;
		const isVisible = row.offsetTop >= list.scrollTop && row.offsetTop + row.offsetHeight <= list.scrollTop + list.clientHeight;
		if (!isVisible) list.scrollTop = row.offsetTop - list.clientHeight / 2;
	}, [selected]);

	return (
		<aside aria-label='Steps' className='flex flex-col lg:h-full lg:min-h-0 p-4 bg-white rounded-xl border border-stone-200 shadow-xs text-[0.9375rem]'>
			<div role='group' aria-label='Model' className='flex p-1 rounded-lg bg-stone-200/70'>
				{MODELS.map((m) => (
					<button
						key={m.id}
						onClick={() => props.onModel(m.id)}
						disabled={isBusy}
						aria-pressed={m.id === model}
						className={clsx(
							"flex-1 py-2.5 lg:py-1.5 rounded-md font-medium",
							m.id === model ? "bg-white shadow-sm text-teal-800" : "text-stone-700 hover:text-stone-950"
						)}
					>
						{m.name}
					</button>
				))}
			</div>
			<p className='mt-1.5 text-sm text-stone-600'>{MODELS.find((m) => m.id === model)?.description}</p>

			<button
				onClick={props.onProcess}
				disabled={!canProcess}
				className='mt-3 py-2.5 rounded-lg bg-teal-700 hover:bg-teal-800 text-white text-base font-semibold disabled:bg-stone-200 disabled:text-stone-600'
			>
				Process
			</button>

			<div className='mt-5 h-7 flex items-center justify-between'>
				<h2 className='text-base font-semibold'>In the photo</h2>
				{selected ? (
					<button onClick={() => props.onSelect(selected)} className='h-7 -mr-2 px-2 rounded-md text-sm font-medium text-teal-800 hover:bg-stone-100'>
						Show all
					</button>
				) : (
					result && <span className='text-sm text-stone-600'>{result.classes.length} found</span>
				)}
			</div>
			{result ? (
				// The list scrolls inside the panel, so Download below it stays in place
				<ul ref={listRef} className='relative mt-1 -mx-2 p-px md:max-lg:grid grid-cols-2 gap-x-6 lg:flex-1 lg:min-h-0 lg:overflow-y-auto lg:fade-bottom [scrollbar-width:thin]'>
					{result.classes.map((c) => (
						<li key={c.name}>
							<button
								onClick={() => props.onSelect(c)}
								aria-pressed={c === selected}
								title={c === selected ? "Show everything again" : `Show only: ${c.name}`}
								className={clsx(
									"w-full flex items-center gap-3 px-2 py-2.5 lg:py-1 rounded-md text-left -outline-offset-2",
									c === selected ? "bg-teal-50 ring-1 ring-teal-600 font-semibold" : "hover:bg-stone-100"
								)}
							>
								<span className='w-4 h-4 rounded ring-1 ring-black/15 shrink-0' style={{ backgroundColor: c.color }} />
								<span className='flex-1 truncate first-letter:uppercase'>{c.name}</span>
								<span className='text-stone-600 tabular-nums'>{formatPercent(c.percent)}</span>
							</button>
						</li>
					))}
				</ul>
			) : (
				<p className='mt-1 lg:flex-1 text-stone-600'>
					Everything found is listed here. Select one to see only that.
				</p>
			)}

			<DownloadMenu photo={photo} result={result} maskOpacity={props.maskOpacity} />
		</aside>
	);
}
