import { useState } from "react";
import clsx from "clsx";
import type { SegmentClass } from "../types";

interface ClassLegendProps {
	classes: SegmentClass[]; // largest first
	selected: SegmentClass | null;
	onSelect: (segmentClass: SegmentClass | null) => void;
}

// Classes that cover less of the photo than this stay hidden until asked for.
const SMALL_PERCENT = 1;

function formatPercent(percent: number): string {
	return percent < 0.1 ? "<0.1%" : `${percent.toFixed(1)}%`;
}

export default function ClassLegend({ classes, selected, onSelect }: ClassLegendProps) {
	const [showAll, setShowAll] = useState(false);

	const largeClasses = classes.filter((c) => c.percent >= SMALL_PERCENT);
	const smallCount = classes.length - largeClasses.length;
	const visibleClasses = showAll ? classes : largeClasses;

	const handleToggleSmall = () => {
		// Don't leave a class selected that is no longer in the list.
		if (showAll && selected && selected.percent < SMALL_PERCENT) onSelect(null);
		setShowAll(!showAll);
	};

	return (
		<section className='mb-8' aria-label='Classes in the photo'>
			<h3 className='text-lg font-semibold text-stone-800'>What's in the photo</h3>
			<p className='text-sm text-stone-500 mb-3'>Select one to see where it is.</p>

			<ul className='flex flex-wrap gap-1 -mx-2'>
				{visibleClasses.map((c) => {
					const isSelected = selected?.name === c.name;
					return (
						<li key={c.name}>
							<button
								onClick={() => onSelect(isSelected ? null : c)}
								aria-pressed={isSelected}
								className={clsx(
									"flex items-center gap-2 px-2 py-1.5 rounded-lg text-sm cursor-pointer",
									isSelected ? "bg-stone-200" : "hover:bg-stone-100"
								)}
							>
								<span className='w-4 h-4 rounded shrink-0' style={{ backgroundColor: c.color }} />
								<span className='text-stone-700'>{c.name}</span>
								<span className='text-stone-500 tabular-nums'>{formatPercent(c.percent)}</span>
							</button>
						</li>
					);
				})}
			</ul>

			{smallCount > 0 && (
				<button
					onClick={handleToggleSmall}
					aria-expanded={showAll}
					className='mt-2 text-sm text-teal-700 hover:underline cursor-pointer'
				>
					{showAll ? "Hide" : "Show"} {smallCount} under {SMALL_PERCENT}%
				</button>
			)}
		</section>
	);
}
