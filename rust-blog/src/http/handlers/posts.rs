use laravel::head::{self, Head};
use laravel::prelude::*;
use laravel::view::View;

use crate::models::Post;

/// Lets load tests ask for bigger pages, like `/?per_page=5000`.
#[laravel::query]
pub struct ListingQuery {
    #[default = 1000]
    #[validate(min_value(1), max_value(10_000))]
    per_page: u64,
}

pub async fn index(Query(query): Query<ListingQuery>) -> laravel::Result<View> {
    let posts = Post::query()
        .with(Post::user)
        .filter(Post::published_at.is_not_null())
        .order_by(Post::published_at.desc())
        .order_by(Post::id.desc())
        .paginate(query.per_page)
        .await?
        .with_query_string();

    head::merge(Head::new().description("Notes and stories, written with Laravel for Rust."));

    Ok(view("blog.index", data! { posts }))
}

pub async fn show(Params(slug): Params<String>) -> laravel::Result<View> {
    let post = Post::query()
        .with(Post::user)
        .filter(Post::slug.eq(&slug))
        .filter(Post::published_at.is_not_null())
        .first_or_fail()
        .await?;

    let description = post.excerpt.clone().unwrap_or_else(|| post.title.clone());
    head::merge(Head::new().title(&post.title).description(&description));

    Ok(view("blog.show", data! { post }))
}
