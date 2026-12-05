use laravel::model::{BelongsTo, Faker, IntoCreate, create, factory, model};
use laravel::prelude::*;
use laravel::time::Timestamp;

use crate::models::User;

#[model]
pub struct Post {
    pub id: u64,
    pub user_id: u64,
    pub title: String,
    pub slug: String,
    pub excerpt: Option<String>,
    pub body: String,
    pub published_at: Option<Timestamp>,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,

    #[belongs_to]
    pub user: BelongsTo<User>,
}

impl Post {
    pub fn is_published(&self) -> bool {
        self.published_at.is_some()
    }
}

#[factory(Post)]
pub struct PostFactory;

impl PostFactory {
    fn definition(fake: &mut Faker) -> impl IntoCreate<Post> {
        let title = fake.sentence();
        let slug = format!("{}-{}", title.slug(), fake.number(1000..=9999));

        create!(Post {
            user: User::factory(),
            title: title,
            slug: slug,
            body: fake.paragraphs(4),
            published_at: laravel::now(),
        })
    }

    pub fn draft(self) -> Self {
        self.state(|post, _| post.published_at(None::<Timestamp>))
    }
}
