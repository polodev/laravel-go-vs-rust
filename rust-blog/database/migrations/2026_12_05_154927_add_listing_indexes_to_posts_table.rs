use laravel::db::AnyTransaction;

pub async fn migrate(tx: &mut AnyTransaction<'_>) -> laravel::Result<()> {
    tx.schema()
        .alter("posts", |table| {
            table.index(["published_at", "id"]);
            table.index(["created_at", "id"]);
        })
        .await
}
