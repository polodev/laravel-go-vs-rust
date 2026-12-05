use laravel::prelude::*;

use crate::models::Post;

pub async fn unique_slug(title: &str) -> laravel::Result<String> {
    let mut base = title.slug();
    if base.is_empty() {
        base = "post".to_string();
    }

    let mut slug = base.clone();
    let mut suffix = 2;
    while Post::query().filter(Post::slug.eq(&slug)).exists().await? {
        slug = format!("{base}-{suffix}");
        suffix += 1;
    }

    Ok(slug)
}
