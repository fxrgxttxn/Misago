from datetime import timedelta

from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response

from ...threads.models import Post, Thread
from ..models import Category

STATS_PERIOD_DAYS = 30


@api_view(["GET"])
def categories_stats(request):
    # Counts include hidden and unapproved content, so this is limited to admins
    if not request.user.is_misago_admin:
        raise PermissionDenied()

    cutoff = timezone.now() - timedelta(days=STATS_PERIOD_DAYS)

    threads_counts = count_by_category(Thread, "started_at", cutoff)
    posts_counts = count_by_category(Post, "posted_at", cutoff)

    results = [
        {
            "id": category.id,
            "name": category.name,
            "threads": threads_counts.get(category.id, 0),
            "posts": posts_counts.get(category.id, 0),
        }
        for category in Category.objects.all_categories()
    ]

    return Response(results)


def count_by_category(model, date_field: str, cutoff) -> dict[int, int]:
    rows = (
        model.objects.filter(**{f"{date_field}__gte": cutoff})
        .order_by()
        .values("category_id")
        .annotate(total=Count("id"))
    )
    return {row["category_id"]: row["total"] for row in rows}
