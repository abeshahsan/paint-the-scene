import { Helmet } from "react-helmet-async";

// The title shown on the browser tab
export default function PageTitle({ title }: { title: string }) {
	return (
		<Helmet>
			<title>{`${title} | Paint the Scene`}</title>
		</Helmet>
	);
}
