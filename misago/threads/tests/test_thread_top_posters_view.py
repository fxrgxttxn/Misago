from django.urls import reverse

from ...categories.synchronize import synchronize_category


def get_top_posters_url(thread):
    return reverse(
        "misago:thread-top-posters",
        kwargs={"thread_id": thread.id, "slug": thread.slug},
    )


def get_posts_count(response, user):
    for poster in response.context["top_posters"]:
        if poster.user_id == user.id:
            return poster.posts
    return None


def test_top_posters_view_counts_posts_per_poster(
    client, thread, thread_reply_factory, other_user, other_user_reply
):
    thread_reply_factory(thread, poster=other_user, content="Second reply")
    synchronize_category(thread.category)

    response = client.get(get_top_posters_url(thread))

    assert response.status_code == 200
    assert get_posts_count(response, other_user) == 2


def test_top_posters_view_skips_hidden_and_unapproved_posts_for_guest(
    client,
    thread,
    other_user,
    other_user_reply,
    other_user_hidden_reply,
    other_user_unapproved_reply,
):
    response = client.get(get_top_posters_url(thread))

    assert response.status_code == 200
    assert get_posts_count(response, other_user) == 1


def test_top_posters_view_redirects_wrong_slug(client, thread):
    response = client.get(
        reverse(
            "misago:thread-top-posters",
            kwargs={"thread_id": thread.id, "slug": "wrong-slug"},
        )
    )

    assert response.status_code == 301
    assert response["location"] == get_top_posters_url(thread)
