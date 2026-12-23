// An invisible file input that fills its parent: a click anywhere on the parent opens the file chooser.
// The parent needs the class "relative".
export default function FileInput({ onPick, disabled }: { onPick: (file: File) => void; disabled?: boolean }) {
	return (
		<input
			type='file'
			accept='image/jpeg,image/png'
			aria-label='Choose a photo'
			disabled={disabled}
			className='absolute inset-0 w-full h-full opacity-0 cursor-pointer disabled:cursor-default'
			onChange={(e) => {
				const file = e.target.files?.[0];
				e.target.value = ""; // so the same file can be chosen again
				if (file) onPick(file);
			}}
		/>
	);
}
