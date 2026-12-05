use laravel::auth::Auth;
use laravel::hash::Password;
use laravel::head::{self, Head};
use laravel::inertia::{self, HttpResponse, Inertia, Page, props};
use laravel::prelude::*;
use laravel::rate_limit::{self, Limit};
use laravel::validation::{ValidRequest, invalid};

use crate::http::handlers::admin_posts;
use crate::models::User;

#[laravel::input]
#[validate(anyone)]
pub struct Login {
    #[transform(lowercase)]
    #[validate(required, email)]
    email: String,
    #[validate(required)]
    password: Password,
    #[serde(default)]
    remember: bool,
}

#[laravel::auth::page(login)]
pub async fn create() -> Page {
    head::merge(Head::new().title("Sign in").hidden_from_robots());

    inertia::render("Auth/Login", props! {})
}

pub async fn store(auth: Auth<User>, login: ValidRequest<Login>) -> laravel::Result<Redirect> {
    let limit = Limit::per_minute(5);
    let key = format!("login:{}|{}", login.email.to_lowercase(), login.request().ip());

    rate_limit::check(&key, limit).await??;

    let Some(user) = auth.validate(&login.email, &login.password).await? else {
        rate_limit::hit(&key, limit).await?;
        invalid!(email => "These credentials do not match our records.");
    };
    if !user.is_admin() {
        invalid!(email => "Only administrators can sign in here.");
    }

    auth.login(&user).remember(login.remember).await?;
    rate_limit::clear(&key).await?;

    Ok(Redirect::intended(admin_posts::index, ()))
}

pub async fn destroy(auth: Auth<User>, inertia: Inertia) -> laravel::Result<HttpResponse> {
    auth.logout().await?;

    inertia.clear_history();

    inertia::location("/")
}
