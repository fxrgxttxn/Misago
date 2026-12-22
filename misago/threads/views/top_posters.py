from dataclasses import dataclass
from typing import TYPE_CHECKING

from django.contrib.auth import get_user_model
from django.db.models import Count
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse

from ..models import Thread
from ..threadtypes import thread_type
from .base import BaseThreadView

if TYPE_CHECKING:
    from ...users.models import User


TOP_POSTERS_LIMIT = 50


@dataclass
class ThreadTopPoster:
    user_id: int | None
    user_name: str
    posts: int
    user: "User | None" = None


class ThreadTopPostersView(BaseThreadView):
    thread_type = thread_type
    template_name: str = "misago/thread/top_posters.html"

    def get(
        self, request: HttpRequest, thread_id: int, slug: str, **kwargs
    ) -> HttpResponse:
        thread = self.get_thread(request, thread_id)

        if thread.slug != slug:
            return redirect(self.get_thread_top_posters_url(thread), permanent=True)

        context = {
            "thread": thread,
            "thread_url": self.get_thread_url(thread),
            "breadcrumbs": self.get_thread_breadcrumbs(request, thread),
            "top_posters": self.get_top_posters(request, thread),
        }
        return render(request, self.template_name, context)

    def get_top_posters(
        self, request: HttpRequest, thread: Thread
    ) -> list[ThreadTopPoster]:
        # Visibility of posts is handled by the posts queryset, so hidden and
        # unapproved posts are only counted for users allowed to see them.
        # order_by() clears the default ordering so it doesn't leak into GROUP BY.
        rows = (
            self.get_posts_queryset(request, thread)
            .order_by()
            .values("poster_id", "poster_name")
            .annotate(posts=Count("id"))
        )

        # Registered users are grouped by account, guests by the name they posted with.
        posters: dict[tuple, ThreadTopPoster] = {}
        for row in rows:
            if row["poster_id"]:
                key = ("user", row["poster_id"])
            else:
                key = ("guest", row["poster_name"])

            if key in posters:
                posters[key].posts += row["posts"]
            else:
                posters[key] = ThreadTopPoster(
                    user_id=row["poster_id"],
                    user_name=row["poster_name"],
                    posts=row["posts"],
                )

        top_posters = sorted(
            posters.values(),
            key=lambda poster: (-poster.posts, poster.user_name.lower()),
        )[:TOP_POSTERS_LIMIT]

        user_ids = [poster.user_id for poster in top_posters if poster.user_id]
        if user_ids:
            users = get_user_model().objects.in_bulk(user_ids)
            for poster in top_posters:
                if poster.user_id:
                    poster.user = users.get(poster.user_id)

        return top_posters

    def get_thread_top_posters_url(self, thread: Thread) -> str:
        return reverse(
            "misago:thread-top-posters",
            kwargs={"thread_id": thread.id, "slug": thread.slug},
        )
