import { useForm } from '@inertiajs/react';
import type { FormEvent } from 'react';

export default function Login() {
    const form = useForm({ email: '', password: '', remember: false });

    function submit(event: FormEvent) {
        event.preventDefault();
        form.post('/login', { onFinish: () => form.reset('password') });
    }

    return (
        <div className="grid min-h-screen bg-stone-50 font-sans text-stone-800 antialiased lg:grid-cols-2">
            <div className="relative hidden flex-col justify-between overflow-hidden bg-stone-900 p-12 text-stone-300 lg:flex">
                <div className="absolute -top-24 -right-24 size-96 rounded-full bg-amber-400/20 blur-3xl" />
                <a href="/" className="relative flex items-center gap-2.5">
                    <span className="grid size-9 place-items-center rounded-lg bg-amber-300 font-serif text-xl text-stone-900">
                        R
                    </span>
                    <span className="font-serif text-2xl text-white">Rust Blog</span>
                </a>
                <div className="relative">
                    <p className="font-serif text-5xl leading-tight text-white">
                        Write it once.
                        <br />
                        <span className="text-amber-300 italic">Publish it everywhere.</span>
                    </p>
                    <p className="mt-6 max-w-sm text-stone-400">
                        The admin dashboard runs on Inertia and React. Readers get fast, server-rendered pages.
                    </p>
                </div>
                <p className="relative text-sm text-stone-500">Laravel for Rust &middot; SQLite</p>
            </div>

            <div className="flex items-center justify-center px-6 py-16">
                <div className="w-full max-w-sm">
                    <h1 className="font-serif text-4xl text-stone-900">Welcome back</h1>
                    <p className="mt-2 text-stone-500">Sign in to manage the blog.</p>

                    <form onSubmit={submit} className="mt-10 space-y-5">
                        <label className="block">
                            <span className="mb-2 block text-sm font-semibold text-stone-800">Email</span>
                            <input
                                type="email"
                                value={form.data.email}
                                onChange={(event) => form.setData('email', event.target.value)}
                                autoComplete="username"
                                autoFocus
                                className="w-full rounded-xl border border-stone-300 bg-white px-4 py-3 outline-none transition focus:border-amber-500 focus:ring-4 focus:ring-amber-100"
                            />
                            {form.errors.email && (
                                <span className="mt-2 block text-sm text-red-600">{form.errors.email}</span>
                            )}
                        </label>
                        <label className="block">
                            <span className="mb-2 block text-sm font-semibold text-stone-800">Password</span>
                            <input
                                type="password"
                                value={form.data.password}
                                onChange={(event) => form.setData('password', event.target.value)}
                                autoComplete="current-password"
                                className="w-full rounded-xl border border-stone-300 bg-white px-4 py-3 outline-none transition focus:border-amber-500 focus:ring-4 focus:ring-amber-100"
                            />
                            {form.errors.password && (
                                <span className="mt-2 block text-sm text-red-600">{form.errors.password}</span>
                            )}
                        </label>
                        <label className="flex cursor-pointer items-center gap-2 text-sm text-stone-600">
                            <input
                                type="checkbox"
                                checked={form.data.remember}
                                onChange={(event) => form.setData('remember', event.target.checked)}
                                className="size-4 accent-amber-600"
                            />
                            Remember me
                        </label>
                        <button
                            type="submit"
                            disabled={form.processing}
                            className="w-full rounded-xl bg-stone-900 px-4 py-3 text-sm font-semibold text-white transition hover:bg-stone-700 disabled:opacity-60"
                        >
                            {form.processing ? 'Signing in…' : 'Sign in'}
                        </button>
                    </form>

                    <a
                        href="/"
                        className="mt-8 block text-center text-sm text-stone-500 transition hover:text-stone-900"
                    >
                        &larr; Back to the blog
                    </a>
                </div>
            </div>
        </div>
    );
}
