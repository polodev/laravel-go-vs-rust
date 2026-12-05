use app::models::{Post, User};
use laravel::model::create;
use laravel::testing::prelude::*;

#[laravel::test]
async fn the_home_page_lists_published_posts_as_html(app: Application) -> laravel::Result<()> {
    let author = User::factory().create().await?;
    create!(Post::factory() { user: &author, title: "A published story" }).await?;
    create!(Post::factory().draft() { user: &author, title: "A secret draft" }).await?;

    app.get("/")
        .await
        .assert_ok()
        .assert_header("content-type", "text/html; charset=utf-8")
        .assert_see("A published story")
        .assert_dont_see("A secret draft");

    Ok(())
}

#[laravel::test]
async fn a_published_post_is_server_rendered(app: Application) -> laravel::Result<()> {
    create!(Post::factory() {
        title: "Server side",
        slug: "server-side",
        body: "First paragraph.\n\nSecond paragraph.",
    })
    .await?;

    app.get("/posts/server-side")
        .await
        .assert_ok()
        .assert_see("<title>Server side · Rust Blog</title>")
        .assert_see("<p>First paragraph.</p>")
        .assert_see("<p>Second paragraph.</p>");

    Ok(())
}

#[laravel::test]
async fn the_home_page_paginates(app: Application) -> laravel::Result<()> {
    let author = User::factory().create().await?;
    Post::factory().count(1001).for_(Post::user, &author).create().await?;

    app.get("/")
        .await
        .assert_ok()
        .assert_see("Page 1 of 2")
        .assert_see("Older");
    app.get("/?page=2")
        .await
        .assert_ok()
        .assert_see("Page 2 of 2")
        .assert_see("Newer");

    Ok(())
}

#[laravel::test]
async fn the_page_size_can_be_raised_for_load_tests(app: Application) -> laravel::Result<()> {
    let author = User::factory().create().await?;
    Post::factory().count(3).for_(Post::user, &author).create().await?;

    app.get("/?per_page=2")
        .await
        .assert_ok()
        .assert_see("Page 1 of 2")
        .assert_see("per_page=2");
    app.get("/?per_page=999999").await.assert_ok().assert_dont_see("Page 1 of");

    Ok(())
}

#[laravel::test]
async fn drafts_are_not_public(app: Application) -> laravel::Result<()> {
    let draft = Post::factory().draft().create().await?;

    app.get(format!("/posts/{}", draft.slug)).await.assert_not_found();

    Ok(())
}

#[laravel::test]
async fn admins_can_log_in_to_the_inertia_dashboard(app: Application) -> laravel::Result<()> {
    let admin = User::factory().admin().create().await?;

    app.post("/login")
        .form([("email", admin.email.as_str()), ("password", "password")])
        .await
        .assert_redirect_to("/admin")
        .assert_authenticated_as(&admin);

    app.get("/admin")
        .acting_as(&admin)
        .await
        .assert_ok()
        .assert_inertia()
        .component("Admin/Posts/Index");

    Ok(())
}

#[laravel::test]
async fn regular_users_cannot_log_in(app: Application) -> laravel::Result<()> {
    let user = User::factory().create().await?;

    app.post("/login")
        .from("/login")
        .form([("email", user.email.as_str()), ("password", "password")])
        .await
        .assert_redirect_back_with_errors(&["email"])
        .assert_guest();

    Ok(())
}

#[laravel::test]
async fn guests_are_sent_to_the_login_page(app: Application) {
    app.get("/admin").await.assert_redirect_to("/login");
}

#[laravel::test]
async fn non_admins_cannot_open_the_dashboard(app: Application) -> laravel::Result<()> {
    let user = User::factory().create().await?;

    app.get("/admin").acting_as(&user).await.assert_forbidden();

    Ok(())
}

#[laravel::test]
async fn admins_can_create_a_post_that_appears_on_the_blog(app: Application) -> laravel::Result<()> {
    let admin = User::factory().admin().create().await?;

    app.post("/admin/posts")
        .acting_as(&admin)
        .json(json!({
            "title": "Hello from the dashboard",
            "excerpt": "Short summary",
            "body": "Body text.",
            "published": true,
        }))
        .await
        .assert_redirect_to("/admin");

    app.assert_database_has(
        "posts",
        json!({ "slug": "hello-from-the-dashboard", "user_id": admin.id }),
    )
    .await;
    app.get("/").await.assert_see("Hello from the dashboard");
    app.get("/posts/hello-from-the-dashboard")
        .await
        .assert_ok()
        .assert_see("Body text.");

    Ok(())
}

#[laravel::test]
async fn posts_need_a_title_and_body(app: Application) -> laravel::Result<()> {
    let admin = User::factory().admin().create().await?;

    app.post("/admin/posts")
        .acting_as(&admin)
        .from("/admin/posts/create")
        .form([("title", ""), ("body", "")])
        .await
        .assert_invalid(&["title", "body"]);

    Ok(())
}
