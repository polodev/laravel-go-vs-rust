import { Link, usePage } from '@inertiajs/react';
import { useEffect, useState, type ReactNode } from 'react';

import type { SharedProps } from '../types';

interface Props {
    title: string;
    description?: string;
    actions?: ReactNode;
    children: ReactNode;
}

export default function AdminLayout({ title, description, actions, children }: Props) {
    const page = usePage<SharedProps>();
    const user = page.props.auth.user;
    const success = page.flash.success;
    const [toast, setToast] = useState<string | null>(null);

    useEffect(() => {
        if (typeof success !== 'string') return;
        setToast(success);
        const timer = setTimeout(() => setToast(null), 3500);
        return () => clearTimeout(timer);
    }, [success]);

    return (
        <div className="min-h-screen bg-stone-100 font-sans text-stone-800 antialiased">
            <header className="bg-stone-900 text-stone-300">
                <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
                    <div className="flex items-center gap-8">
                        <Link href="/admin" className="flex items-center gap-2.5">
                            <span className="grid size-8 place-items-center rounded-lg bg-amber-300 font-serif text-lg text-stone-900">
                                R
                            </span>
                            <span className="font-serif text-xl text-white">Rust Blog</span>
                            <span className="rounded-md bg-white/10 px-2 py-0.5 text-[11px] font-semibold tracking-wider text-amber-200 uppercase">
                                Admin
                            </span>
                        </Link>
                        <nav className="hidden items-center gap-1 text-sm font-medium sm:flex">
                            <NavLink href="/admin" active={page.url === '/admin' || page.url.startsWith('/admin?')}>
                                Posts
                            </NavLink>
                            <NavLink href="/admin/posts/create" active={page.url === '/admin/posts/create'}>
                                New post
                            </NavLink>
                        </nav>
                    </div>
                    <div className="flex items-center gap-4 text-sm">
                        <a href="/" className="hidden transition hover:text-white sm:inline">
                            View site &#8599;
                        </a>
                        {user && (
                            <span className="hidden items-center gap-2 md:flex">
                                <span className="grid size-7 place-items-center rounded-full bg-amber-200 text-xs font-bold text-amber-900">
                                    {user.name.charAt(0)}
                                </span>
                                <span className="text-white">{user.name}</span>
                            </span>
                        )}
                        <Link
                            href="/logout"
                            method="post"
                            as="button"
                            className="rounded-full border border-white/20 px-3 py-1.5 text-white transition hover:bg-white/10"
                        >
                            Log out
                        </Link>
                    </div>
                </div>
            </header>

            <main className="mx-auto max-w-6xl px-6 py-10">
                <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
                    <div>
                        <h1 className="font-serif text-4xl text-stone-900">{title}</h1>
                        {description && <p className="mt-1 text-stone-500">{description}</p>}
                    </div>
                    {actions}
                </div>
                {children}
            </main>

            {toast && (
                <div
                    role="status"
                    className="fixed right-6 bottom-6 flex items-center gap-2 rounded-xl bg-stone-900 px-5 py-3 text-sm font-medium text-white shadow-lg"
                >
                    <span className="size-2 rounded-full bg-emerald-400" />
                    {toast}
                </div>
            )}
        </div>
    );
}

function NavLink({ href, active, children }: { href: string; active: boolean; children: ReactNode }) {
    return (
        <Link
            href={href}
            className={`rounded-lg px-3 py-2 transition ${active ? 'bg-white/10 text-white' : 'hover:bg-white/5 hover:text-white'}`}
        >
            {children}
        </Link>
    );
}
