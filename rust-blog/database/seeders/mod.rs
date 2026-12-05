mod posts;

use laravel::db::seeder;
use laravel::model::create;
use laravel::prelude::*;

use crate::models::{Post, User};

pub use posts::posts;

#[seeder(default, without_events)]
pub async fn database() -> laravel::Result<()> {
    let admin = create!(User::factory().admin() {
        name: "Hello Admin",
        email: "hello@gmail.com",
    })
    .await?;

    let count = SAMPLE_POSTS.len() as i64;
    for (index, (title, excerpt, body)) in SAMPLE_POSTS.iter().enumerate() {
        let hours_ago = (count - index as i64) * 26;
        let published_at = (laravel::now() - hours_ago.hours()).timestamp();

        create!(Post {
            user: &admin,
            title: *title,
            slug: title.slug(),
            excerpt: excerpt.to_string(),
            body: *body,
            published_at: published_at,
        })
        .await?;
    }

    posts().await
}

const SAMPLE_POSTS: [(&str, &str, &str); 4] = [
    (
        "Hello, Laravel for Rust",
        "A first look at building a small blog with the new Rust flavour of Laravel.",
        "Laravel now speaks Rust. The same ideas we know from PHP are here: routes, handlers, models, migrations, validation and Inertia.\n\n\
         This blog is a tiny experiment. The public pages are rendered on the server with Jinja templates, so search engines see real HTML. The admin area is an Inertia + React app.\n\n\
         Everything is stored in a single SQLite file, which keeps the setup to almost nothing.",
    ),
    (
        "Why the public side skips Inertia",
        "Server-rendered HTML for readers, a single-page app for the editor.",
        "Readers arrive from search engines and shared links. They need fast, complete HTML on the very first request, with a proper title and description.\n\n\
         Editors are different. They stay logged in, move between screens and submit forms. That is where Inertia shines: no full page reloads, inline validation errors and a snappy interface.\n\n\
         Splitting the two keeps each side simple.",
    ),
    (
        "Roles without a roles table",
        "One role column on the users table is all a small blog needs.",
        "For this project a user is either an admin or a regular user. A single role column on the users table covers that.\n\n\
         A policy checks the role, and a small middleware guards every admin route. Non-admins cannot even sign in to the dashboard.\n\n\
         If the rules ever grow, the column can become a proper relation later.",
    ),
    (
        "Writing your first post",
        "Sign in, open the dashboard, write, publish. That's the whole workflow.",
        "Open /login and sign in with the admin account. You land on the posts dashboard.\n\n\
         Click New post, give it a title, an optional excerpt and a body. Leave Published checked to make it visible right away, or uncheck it to keep a draft.\n\n\
         Published posts appear on the home page immediately, newest first.",
    ),
];
