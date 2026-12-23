import { Layers } from "lucide-react";
import { Link, NavLink } from "react-router-dom";

// The current page has a line under its name, so it doesn't depend on colour alone
const linkStyle = ({ isActive }: { isActive: boolean }) =>
	`h-full flex items-center px-1 border-b-2 ${
		isActive ? "border-teal-700 text-teal-800" : "border-transparent text-stone-600 hover:text-stone-900"
	}`;

export default function Header() {
	return (
		<header className='bg-white border-b border-stone-200'>
			<div className='h-14 max-w-400 mx-auto px-4 flex items-center gap-6 sm:gap-10'>
				<Link to='/' className='flex items-center gap-2.5 text-lg font-semibold'>
					<span className='p-1.5 rounded-lg bg-teal-700 text-white'>
						<Layers className='w-5 h-5' />
					</span>
					Paint the Scene
				</Link>
				<nav className='h-full flex gap-5 font-medium'>
					<NavLink to='/' className={linkStyle}>
						Home
					</NavLink>
					<NavLink to='/about' className={linkStyle}>
						About
					</NavLink>
				</nav>
			</div>
		</header>
	);
}
