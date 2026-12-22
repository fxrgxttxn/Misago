from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from ...threads.models import Post, Thread

api_link = reverse("misago:api:categories-stats")

excluded_datetime = timezone.now() - timedelta(days=60)


def get_stats_for(response_data, category):
    return next(item for item in response_data if item["id"] == category.id)


def test_stats_api_denies_anonymous_user(client, default_category):
    response = client.get(api_link)
    assert response.status_code == 403


def test_stats_api_denies_regular_user(user_client, default_category):
    response = user_client.get(api_link)
    assert response.status_code == 403


def test_stats_api_returns_zeroed_entry_for_empty_category(
    admin_client, default_category
):
    response = admin_client.get(api_link)
    assert response.status_code == 200

    stats = get_stats_for(response.json(), default_category)
    assert stats["name"] == default_category.name
    assert stats["threads"] == 0
    assert stats["posts"] == 0


def test_stats_api_counts_recent_threads_and_posts(
    admin_client, thread_factory, default_category
):
    thread_factory(default_category)  # thread with its first post
    thread_factory(default_category)

    response = admin_client.get(api_link)
    stats = get_stats_for(response.json(), default_category)
    assert stats["threads"] == 2
    assert stats["posts"] == 2


def test_stats_api_excludes_old_threads_and_posts(
    admin_client, thread_factory, default_category
):
    thread_factory(default_category, started_at=excluded_datetime)

    response = admin_client.get(api_link)
    stats = get_stats_for(response.json(), default_category)
    assert stats["threads"] == 0
    assert stats["posts"] == 0


def test_stats_api_counts_posts_by_their_own_date(
    admin_client, thread_factory, default_category, post_factory
):
    thread = thread_factory(default_category)
    post_factory(thread, posted_at=excluded_datetime)

    response = admin_client.get(api_link)
    stats = get_stats_for(response.json(), default_category)
    assert stats["threads"] == 1
    assert stats["posts"] == 1


def test_stats_api_counts_per_category(
    admin_client, thread_factory, default_category, other_category
):
    thread_factory(default_category)
    thread_factory(other_category)
    thread_factory(other_category)

    response = admin_client.get(api_link)
    data = response.json()
    assert get_stats_for(data, default_category)["threads"] == 1
    assert get_stats_for(data, other_category)["threads"] == 2
    assert get_stats_for(data, other_category)["posts"] == 2
