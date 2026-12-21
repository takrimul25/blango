from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from blog.models import Post


class PostUserFilteringTestCase(TestCase):
    """User-based filtering in PostViewSet.get_queryset():

    - anonymous users see published Posts only
    - staff users see every Post
    - other logged in users see published Posts plus their own drafts
    """

    def setUp(self):
        user_model = get_user_model()
        self.author = user_model.objects.create_user(
            email="author@example.com", password="password"
        )
        self.other = user_model.objects.create_user(
            email="other@example.com", password="password"
        )
        self.staff = user_model.objects.create_user(
            email="staff@example.com", password="password", is_staff=True
        )

        def make_post(slug, published_at):
            return Post.objects.create(
                author=self.author,
                published_at=published_at,
                title=slug,
                slug=slug,
                summary="Summary",
                content="Content",
            )

        make_post("published", timezone.now() - timedelta(days=1))
        make_post("draft", None)
        make_post("scheduled", timezone.now() + timedelta(days=1))

    def slugs_for(self, user=None):
        # The Post list is cached per Authorization header, so authenticate
        # with a token (a unique header per user) rather than force_authenticate.
        client = APIClient()
        if user is not None:
            token = Token.objects.create(user=user)
            client.credentials(HTTP_AUTHORIZATION="Token " + token.key)
        resp = client.get("/api/v1/posts/")
        self.assertEqual(resp.status_code, 200)
        return {p["slug"] for p in resp.json()["results"]}

    def test_anonymous_sees_published_only(self):
        self.assertEqual(self.slugs_for(), {"published"})

    def test_other_user_cannot_see_someone_elses_drafts(self):
        self.assertEqual(self.slugs_for(self.other), {"published"})

    def test_author_sees_own_drafts(self):
        self.assertEqual(
            self.slugs_for(self.author), {"published", "draft", "scheduled"}
        )

    def test_staff_sees_everything(self):
        self.assertEqual(
            self.slugs_for(self.staff), {"published", "draft", "scheduled"}
        )
