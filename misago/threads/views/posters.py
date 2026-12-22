from django.db.models import Count, Max
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from ...users.models import User
from ..threadtypes import thread_type
from .base import BaseThreadView


class PostersView(BaseThreadView):
    template_name: str
    limit: int = 50

    def get(
        self, request: HttpRequest, thread_id: int, slug: str, **kwargs
    ) -> HttpResponse:
        thread = self.get_thread(
            request, thread_id, select_related=("category", "starter")
        )

        if thread.slug != slug:
            return redirect(self.get_posters_url(thread), permanent=True)

        return render(
            request,
            self.template_name,
            self.get_context_data(request, thread),
        )

    def get_context_data(self, request: HttpRequest, thread) -> dict:
        return {
            "thread": thread,
            "thread_url": self.get_thread_url(thread),
            "breadcrumbs": self.get_thread_breadcrumbs(request, thread),
            "posters": self.get_posters(request, thread),
        }

    def get_posters(self, request: HttpRequest, thread) -> list[dict]:
        queryset = (
            self.get_posts_queryset(request, thread)
            .order_by()
            .values("poster_id")
            .annotate(posts=Count("id"), name=Max("poster_name"))
            .order_by("-posts", "name")
        )

        rows = list(queryset[: self.limit])

        users = User.objects.in_bulk(
            [row["poster_id"] for row in rows if row["poster_id"]]
        )

        return [
            {
                "user": users.get(row["poster_id"]),
                "name": row["name"],
                "posts": row["posts"],
            }
            for row in rows
        ]

    def get_posters_url(self, thread) -> str:
        raise NotImplementedError()


class ThreadPostersView(PostersView):
    thread_type = thread_type
    template_name = "misago/thread/posters.html"

    def get_posters_url(self, thread) -> str:
        from django.urls import reverse

        return reverse(
            "misago:thread-posters",
            kwargs={"thread_id": thread.id, "slug": thread.slug},
        )
