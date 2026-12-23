import { Link } from "react-router-dom";
import PageTitle from "../components/PageTitle";

export default function NotFoundPage() {
	return (
		<main className='max-w-3xl mx-auto sm:my-4 px-4 sm:px-10 py-8 bg-white sm:rounded-xl border-stone-200 sm:border shadow-xs'>
			<PageTitle title='Page not found' />
			<h1 className='text-2xl font-semibold text-stone-900'>Page not found</h1>
			<p className='text-stone-600 mb-5'>There is nothing at this address.</p>
			<Link to='/' className='text-teal-800 font-medium underline'>
				Go to the start page
			</Link>
		</main>
	);
}
