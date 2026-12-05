import { Link, router } from '@inertiajs/react';

import AdminLayout from '../../../layouts/AdminLayout';
import type { Paginator, Post } from '../../../types';

interface Props {
    posts: Paginator<Post>;
    stats: { total: number; published: number; drafts: number };
}

const dateFormat = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', year: 'numeric' });

export default function Index({ posts, stats }: Props) {
    function destroy(post: Post) {
        if (window.confirm(`Delete “${post.title}”? This cannot be undone.`)) {
            router.delete(`/admin/posts/${post.id}`, { preserveScroll: true });
        }
    }

    return (
        <AdminLayout
            title="Posts"
            description="Create, edit and publish articles."
            actions={
                <Link
                    href="/admin/posts/create"
                    className="rounded-xl bg-stone-900 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-stone-700"
                >
                    + New post
                </Link>
            }
        >
            <div className="mb-8 grid gap-4 sm:grid-cols-3">
                <Stat label="Total posts" value={stats.total} />
                <Stat label="Published" value={stats.published} accent />
                <Stat label="Drafts" value={stats.drafts} />
            </div>

            {posts.last_page > 1 && (
                <div className="mb-4 flex items-center justify-between text-sm text-stone-500">
                    <span>
                        Showing {posts.from}–{posts.to} of {posts.total}
                    </span>
                    <div className="flex gap-2">
                        <PageLink href={posts.prev_page_url} label="← Previous" />
                        <PageLink href={posts.next_page_url} label="Next →" />
                    </div>
                </div>
            )}

            <div className="overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-sm">
                {posts.data.length === 0 ? (
                    <div className="p-16 text-center">
                        <p className="font-serif text-2xl text-stone-900">No posts yet</p>
                        <p className="mt-2 text-stone-500">Your first article is one click away.</p>
                    </div>
                ) : (
                    <table className="w-full text-left text-sm">
                        <thead className="border-b border-stone-200 bg-stone-50 text-xs font-semibold tracking-wider text-stone-500 uppercase">
                            <tr>
                                <th className="px-6 py-3">Title</th>
                                <th className="hidden px-6 py-3 md:table-cell">Author</th>
                                <th className="px-6 py-3">Status</th>
                                <th className="hidden px-6 py-3 sm:table-cell">Created</th>
                                <th className="px-6 py-3 text-right">Actions</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-stone-100">
                            {posts.data.map((post) => (
                                <tr key={post.id} className="transition hover:bg-stone-50">
                                    <td className="px-6 py-4">
                                        <Link
                                            href={`/admin/posts/${post.id}/edit`}
                                            className="font-medium text-stone-900 hover:underline"
                                        >
                                            {post.title}
                                        </Link>
                                        <p className="mt-0.5 text-xs text-stone-400">/posts/{post.slug}</p>
                                    </td>
                                    <td className="hidden px-6 py-4 text-stone-600 md:table-cell">{post.user?.name}</td>
                                    <td className="px-6 py-4">
                                        {post.published_at ? (
                                            <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">
                                                Published
                                            </span>
                                        ) : (
                                            <span className="rounded-full bg-stone-100 px-2.5 py-1 text-xs font-semibold text-stone-600">
                                                Draft
                                            </span>
                                        )}
                                    </td>
                                    <td className="hidden px-6 py-4 text-stone-500 sm:table-cell">
                                        {dateFormat.format(new Date(post.created_at))}
                                    </td>
                                    <td className="px-6 py-4">
                                        <div className="flex justify-end gap-2">
                                            {post.published_at && (
                                                <a
                                                    href={`/posts/${post.slug}`}
                                                    target="_blank"
                                                    className="rounded-lg px-3 py-1.5 font-medium text-stone-600 transition hover:bg-stone-100"
                                                >
                                                    View
                                                </a>
                                            )}
                                            <Link
                                                href={`/admin/posts/${post.id}/edit`}
                                                className="rounded-lg px-3 py-1.5 font-medium text-stone-600 transition hover:bg-stone-100"
                                            >
                                                Edit
                                            </Link>
                                            <button
                                                type="button"
                                                onClick={() => destroy(post)}
                                                className="rounded-lg px-3 py-1.5 font-medium text-red-600 transition hover:bg-red-50"
                                            >
                                                Delete
                                            </button>
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </div>
        </AdminLayout>
    );
}

function Stat({ label, value, accent = false }: { label: string; value: number; accent?: boolean }) {
    return (
        <div
            className={`rounded-2xl border p-6 shadow-sm ${accent ? 'border-amber-200 bg-amber-50' : 'border-stone-200 bg-white'}`}
        >
            <p className="text-sm font-medium text-stone-500">{label}</p>
            <p className="mt-2 font-serif text-4xl text-stone-900">{value}</p>
        </div>
    );
}

function PageLink({ href, label }: { href: string | null; label: string }) {
    if (!href) {
        return <span className="rounded-lg border border-stone-200 px-3 py-1.5 text-stone-300">{label}</span>;
    }

    return (
        <Link
            href={href}
            className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 font-medium text-stone-700 hover:border-stone-900"
        >
            {label}
        </Link>
    );
}
