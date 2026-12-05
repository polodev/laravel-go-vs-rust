import PostForm from '../../../components/PostForm';
import AdminLayout from '../../../layouts/AdminLayout';

export default function Create() {
    return (
        <AdminLayout title="New post" description="Write something worth reading.">
            <PostForm />
        </AdminLayout>
    );
}
