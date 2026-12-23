import { useEffect } from "react";

// Sets the title shown on the browser tab
export default function PageTitle({ title }: { title: string }) {
	useEffect(() => {
		document.title = `${title} | Paint the Scene`;
	}, [title]);

	return null;
}
