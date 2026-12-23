import { useEffect, useRef } from "react";
import { drawClassMask } from "../utils/pictures";

interface PictureProps {
	photoUrl: string;
	mask?: string; // without it, only the photo shows
	maskOpacity?: number;
	maskPixels?: ImageData | null;
	onlyColor?: string; // the colour of the one class to show
}

// All layers fill the frame in the same way, so they lie exactly on each other
const LAYER = "absolute inset-0 w-full h-full object-contain transition-opacity";

export default function Picture({ photoUrl, mask, maskOpacity, maskPixels, onlyColor }: PictureProps) {
	const classMaskRef = useRef<HTMLCanvasElement>(null);

	// For one class, draw only its part of the mask
	useEffect(() => {
		if (maskPixels && onlyColor && classMaskRef.current) drawClassMask(classMaskRef.current, maskPixels, onlyColor);
	}, [maskPixels, onlyColor]);

	return (
		<>
			<img src={photoUrl} alt='Your photo' draggable={false} className={LAYER} />
			{mask && !onlyColor && (
				<img
					src={mask}
					alt='Everything found, each in its own colour'
					draggable={false}
					className={LAYER}
					style={{ opacity: maskOpacity }}
				/>
			)}
			{onlyColor && <canvas ref={classMaskRef} className={LAYER} style={{ opacity: maskOpacity }} />}
		</>
	);
}
