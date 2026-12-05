use laravel::foundation::ApplicationBuilder;
use laravel::head::{Head, OgType};
use laravel::{Application, inertia, model};

use crate::http::middleware::{HandleInertiaRequests, share_auth_with_views};
use crate::models::User;
use crate::routes;

laravel::db::migrations!(fn migrations = "database/migrations");

pub fn configure() -> ApplicationBuilder {
    Application::configure()
        .with_migrations(migrations())
        .with_schema(laravel::db::schema!("database/schema"))
        .with_auth(|auth, _| {
            auth.session::<model::Users<User>>();
        })
        .with_routing(|routing, _| {
            routing
                .web(routes::web::routes)
                .api(routes::api::routes)
                .channels(routes::channels::routes)
                .health("/up");
        })
        .with_head(|head, config| {
            head.defaults(
                Head::new()
                    .description("Notes and stories, written with Laravel for Rust.")
                    .canonical()
                    .og_type(OgType::Website)
                    .og_site_name(&config.app.name),
            );
        })
        .with_views(|views, _| {
            views.minijinja(|environment| {
                environment.add_filter("paragraphs", paragraphs);
                environment.add_function("year", || laravel::now().year());
                environment.add_filter("reading_time", |body: String| {
                    (body.split_whitespace().count() / 200).max(1)
                });
            });
        })
        .with_middleware(|middleware, _| {
            middleware.web(|web| {
                web.append(inertia::middleware(HandleInertiaRequests))
                    .append(share_auth_with_views);
            });
        })
}

fn paragraphs(body: String) -> Vec<String> {
    body.replace("\r\n", "\n")
        .split("\n\n")
        .map(str::trim)
        .filter(|paragraph| !paragraph.is_empty())
        .map(String::from)
        .collect()
}

pub fn create() -> Application {
    configure().create()
}
