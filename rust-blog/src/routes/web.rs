use laravel::auth::{Authenticate, RedirectIfAuthenticated};
use laravel::http::middleware::PreventRequestForgery;
use laravel::prelude::*;

use crate::http::handlers::{admin_posts, posts, sessions};
use crate::http::middleware::require_admin;

pub fn routes(route: &mut Router) {
    route.get("/", posts::index);
    route.get("/posts/{slug}", posts::show);

    route.middleware(RedirectIfAuthenticated).group(|route| {
        route.get("/login", sessions::create);
        route.post("/login", sessions::store);
    });

    route.middleware(Authenticate).group(|route| {
        route.post("/logout", sessions::destroy);
    });

    route
        .prefix("/admin")
        .middleware((Authenticate, require_admin))
        .group(|route| {
            route.get("/", admin_posts::index);
            route.get("/posts/create", admin_posts::create);
            route.post("/posts", admin_posts::store);
            route.get("/posts/{post}/edit", admin_posts::edit);
            route.put("/posts/{post}", admin_posts::update);
            route.delete("/posts/{post}", admin_posts::destroy);
        });

    route
        .fallback(async || laravel::abort(404))
        .without_middleware::<PreventRequestForgery>();
}
