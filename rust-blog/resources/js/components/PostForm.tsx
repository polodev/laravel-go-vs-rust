import { Link, useForm } from '@inertiajs/react';
import type { FormEvent } from 'react';

import type { Post } from '../types';

interface Props {
    post?: Post;
}

export default function PostForm({ post }: Props) {
    const form = useForm({
        title: post?.title ?? '',
        excerpt: post?.excerpt ?? '',
        body: post?.body ?? '',
        published: post ? post.published_at !== null : true,
    });

    function submit(event: FormEvent) {
        event.preventDefault();
        if (post) {
            form.put(`/admin/posts/${post.id}`);
        } else {
            form.post('/admin/posts');
        }
    }

    return (
        <form onSubmit={submit} className="grid gap-6 lg:grid-cols-[1fr_280px]">
            <div className="space-y-5 rounded-2xl border border-stone-200 bg-white p-7 shadow-sm">
                <Field label="Title" error={form.errors.title}>
                    <input
                        type="text"
                        value={form.data.title}
                        onChange={(event) => form.setData('title', event.target.value)}
                        placeholder="A great headline"
                        className="w-full rounded-xl border border-stone-300 px-4 py-3 font-serif text-2xl text-stone-900 outline-none transition focus:border-amber-500 focus:ring-4 focus:ring-amber-100"
                        autoFocus
                    />
                </Field>
                <Field
                    label="Excerpt"
                    hint="Optional. Shown on the home page and in search results."
                    error={form.errors.excerpt}
                >
                    <textarea
                        value={form.data.excerpt}
                        onChange={(event) => form.setData('excerpt', event.target.value)}
                        rows={2}
                        placeholder="One or two sentences that sum up the post."
                        className="w-full resize-none rounded-xl border border-stone-300 px-4 py-3 outline-none transition focus:border-amber-500 focus:ring-4 focus:ring-amber-100"
                    />
                </Field>
                <Field label="Body" hint="Separate paragraphs with a blank line." error={form.errors.body}>
                    <textarea
                        value={form.data.body}
                        onChange={(event) => form.setData('body', event.target.value)}
                        rows={16}
                        placeholder="Start writing…"
                        className="w-full rounded-xl border border-stone-300 px-4 py-3 leading-7 outline-none transition focus:border-amber-500 focus:ring-4 focus:ring-amber-100"
                    />
                </Field>
            </div>

            <aside className="space-y-5">
                <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
                    <h2 className="text-sm font-semibold text-stone-900">Visibility</h2>
                    <label className="mt-4 flex cursor-pointer items-start gap-3">
                        <input
                            type="checkbox"
                            checked={form.data.published}
                            onChange={(event) => form.setData('published', event.target.checked)}
                            className="mt-1 size-4 accent-amber-600"
                        />
                        <span>
                            <span className="block text-sm font-medium text-stone-800">Published</span>
                            <span className="block text-xs text-stone-500">
                                Visible on the public blog. Uncheck to keep it as a draft.
                            </span>
                        </span>
                    </label>
                    <button
                        type="submit"
                        disabled={form.processing}
                        className="mt-6 w-full rounded-xl bg-stone-900 px-4 py-3 text-sm font-semibold text-white transition hover:bg-stone-700 disabled:opacity-60"
                    >
                        {form.processing ? 'Saving…' : post ? 'Save changes' : 'Create post'}
                    </button>
                    <Link
                        href="/admin"
                        className="mt-3 block text-center text-sm font-medium text-stone-500 transition hover:text-stone-900"
                    >
                        Cancel
                    </Link>
                </div>
                {post?.published_at && (
                    <a
                        href={`/posts/${post.slug}`}
                        target="_blank"
                        className="block rounded-2xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-900 transition hover:bg-amber-100"
                    >
                        View the live post &#8599;
                    </a>
                )}
            </aside>
        </form>
    );
}

function Field({
    label,
    hint,
    error,
    children,
}: {
    label: string;
    hint?: string;
    error?: string;
    children: React.ReactNode;
}) {
    return (
        <label className="block">
            <span className="mb-2 block text-sm font-semibold text-stone-800">{label}</span>
            {children}
            {error ? (
                <span className="mt-2 block text-sm text-red-600">{error}</span>
            ) : (
                hint && <span className="mt-2 block text-xs text-stone-500">{hint}</span>
            )}
        </label>
    );
}
