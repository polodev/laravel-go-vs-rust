mod handle_inertia_requests;

use laravel::http::{Next, middleware};
use laravel::prelude::*;

use crate::models::AdminPolicy;

pub use handle_inertia_requests::HandleInertiaRequests;

#[middleware]
pub async fn share_auth_with_views(request: Request, next: Next) -> laravel::Result<Response> {
    laravel::view::share("signed_in", request.authenticated().await?);

    Ok(next.run(request).await)
}

#[middleware]
pub async fn require_admin(request: Request, next: Next) -> laravel::Result<Response> {
    request.authorize(AdminPolicy::access, ()).await?;

    Ok(next.run(request).await)
}
