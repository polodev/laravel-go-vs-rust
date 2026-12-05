use laravel::head::{self, Head};
use laravel::inertia::{self, Page, props};
use laravel::model::{create, update};
use laravel::prelude::*;
use laravel::time::Timestamp;
use serde_json::json;

use crate::actions;
use crate::models::{Post, User};

#[laravel::input]
#[validate(authenticated)]
pub struct PostForm {
    #[validate(required, max_length(255))]
    title: String,
    #[validate(max_length(500))]
    excerpt: Option<String>,
    #[validate(required)]
    body: String,
    #[serde(default)]
    published: bool,
}

#[laravel::auth::page(home)]
pub async fn index() -> laravel::Result<Page> {
    let posts = Post::query()
        .with(Post::user)
        .latest(Post::created_at)
        .order_by(Post::id.desc())
        .paginate(1000)
        .await?;

    let total = Post::query().count().await?;
    let published = Post::query().filter(Post::published_at.is_not_null()).count().await?;

    head::merge(Head::new().title("Posts").hidden_from_robots());

    Ok(inertia::render(
        "Admin/Posts/Index",
        props! {
            posts,
            stats => json!({ "total": total, "published": published, "drafts": total - published }),
        },
    ))
}

pub async fn create() -> Page {
    head::merge(Head::new().title("New post").hidden_from_robots());

    inertia::render("Admin/Posts/Create", props! {})
}

pub async fn store(
    Authenticated(user): Authenticated<User>,
    Valid(form): Valid<PostForm>,
) -> laravel::Result<Redirect> {
    let slug = actions::posts::unique_slug(&form.title).await?;
    let published_at: Option<Timestamp> = form.published.then(|| laravel::now().timestamp());

    create!(Post {
        user: &user,
        title: &form.title,
        slug: slug,
        excerpt: form.excerpt.clone(),
        body: &form.body,
        published_at: published_at,
    })
    .await?;

    inertia::flash("success", "Post created.")?;

    Ok(redirect!(index))
}

pub async fn edit(post: Post) -> Page {
    head::merge(Head::new().title("Edit post").hidden_from_robots());

    inertia::render("Admin/Posts/Edit", props! { post })
}

pub async fn update(mut post: Post, Valid(form): Valid<PostForm>) -> laravel::Result<Redirect> {
    let published_at = match (form.published, post.published_at) {
        (false, _) => None,
        (true, Some(at)) => Some(at),
        (true, None) => Some(laravel::now().timestamp()),
    };

    update!(post {
        title: &form.title,
        excerpt: form.excerpt.clone(),
        body: &form.body,
        published_at: published_at,
    })
    .await?;

    inertia::flash("success", "Post updated.")?;

    Ok(redirect!(index))
}

pub async fn destroy(post: Post) -> laravel::Result<Redirect> {
    post.delete().await?;

    inertia::flash("success", "Post deleted.")?;

    Ok(redirect!(index))
}
