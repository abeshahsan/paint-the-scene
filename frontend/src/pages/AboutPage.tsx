import PageTitle from "../components/PageTitle";

const MODELS = [
	{ option: "Fast", name: "SegFormer-B1", time: "38 ms", score: "42.2%" },
	{ option: "Balanced", name: "DeepLabV3+ ResNet-101", time: "120 ms", score: "45.8%" },
	{ option: "Accurate", name: "Mask2Former Swin-Large", time: "319 ms", score: "56.0%" },
];

export default function AboutPage() {
	return (
		<main className='max-w-3xl mx-auto sm:my-4 px-4 sm:px-10 py-8 bg-white sm:rounded-xl border-stone-200 sm:border shadow-xs text-stone-700'>
			<PageTitle title='About' />
			<h1 className='text-2xl font-semibold text-stone-900'>About Paint the Scene</h1>
			<p className='mb-4'>Semantic segmentation: naming every pixel of a photo.</p>
			<p>
				Choose a photo, and the app marks what each part of it is: wall, sky, person, chair and so on, 150 kinds
				in all. It runs on your own computer and doesn't save your photos.
			</p>

			<h2 className='mt-10 mb-2 text-lg font-semibold text-stone-900'>The three models</h2>
			<table className='w-full text-left text-sm sm:text-base'>
				<thead className='text-sm text-stone-600'>
					<tr>
						<th className='py-1 pr-3 font-normal'>Option</th>
						<th className='py-1 pr-3 font-normal'>Model</th>
						<th className='py-1 pr-3 font-normal'>Time</th>
						<th className='py-1 font-normal'>mIoU</th>
					</tr>
				</thead>
				<tbody>
					{MODELS.map((model) => (
						<tr key={model.option}>
							<td className='py-1 pr-3 font-medium text-stone-900'>{model.option}</td>
							<td className='py-1 pr-3'>{model.name}</td>
							<td className='py-1 pr-3 whitespace-nowrap'>{model.time}</td>
							<td className='py-1'>{model.score}</td>
						</tr>
					))}
				</tbody>
			</table>
			<p className='mt-2 text-sm text-stone-600'>
				Time per photo on an RTX 4050 Laptop GPU. mIoU is the overlap between the model's answer and the true one,
				averaged over 150 classes and measured on the 2000 validation photos of ADE20K.
			</p>

			<h2 className='mt-10 mb-2 text-lg font-semibold text-stone-900'>Photos</h2>
			<p>JPG or PNG, up to 10 MB and 50 megapixels.</p>

			<h2 className='mt-10 mb-2 text-lg font-semibold text-stone-900'>API</h2>
			<p>
				Send a photo to <code className='text-sm'>POST /api/segment?model=fast</code> and get the mask and the
				classes back.
			</p>

			<h2 className='mt-10 mb-2 text-lg font-semibold text-stone-900'>Open source</h2>
			<p>
				The code is on{" "}
				<a href='https://github.com/abeshahsan/paint-the-scene' className='text-teal-800 font-medium underline'>
					GitHub
				</a>{" "}
				under the MIT licence.
			</p>
		</main>
	);
}
