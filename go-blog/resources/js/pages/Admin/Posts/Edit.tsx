import PostForm from '../../../components/PostForm';
import AdminLayout from '../../../layouts/AdminLayout';
import type { Post } from '../../../types';

export default function Edit({ post }: { post: Post }) {
    return (
        <AdminLayout title="Edit post" description={post.title}>
            <PostForm post={post} />
        </AdminLayout>
    );
}
