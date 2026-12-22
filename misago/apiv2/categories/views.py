from datetime import timedelta

from django.db.models import Count
from django.http import HttpRequest, JsonResponse
from django.utils import timezone
from rest_framework.decorators import api_view

from ...categories.models import Category
from ...permissions.enums import CategoryPermission
from ...threads.models import Post, Thread

ACTIVITY_DAYS = 30


@api_view(["GET"])
def categories_activity(request: HttpRequest) -> JsonResponse:
    categories_ids = list(
        request.user_permissions.permissions["categories"][CategoryPermission.BROWSE]
    )
    since = timezone.now() - timedelta(days=ACTIVITY_DAYS)

    threads = dict(
        Thread.objects.filter(
            category_id__in=categories_ids,
            started_at__gte=since,
            is_hidden=False,
            is_unapproved=False,
        )
        .order_by()
        .values_list("category_id")
        .annotate(total=Count("id"))
    )
    posts = dict(
        Post.objects.filter(
            category_id__in=categories_ids,
            posted_at__gte=since,
            is_hidden=False,
            is_unapproved=False,
        )
        .order_by()
        .values_list("category_id")
        .annotate(total=Count("id"))
    )

    results = [
        {
            "id": category_id,
            "name": name,
            "threads": threads.get(category_id, 0),
            "posts": posts.get(category_id, 0),
        }
        for category_id, name in Category.objects.filter(id__in=categories_ids)
        .order_by("lft")
        .values_list("id", "name")
    ]

    return JsonResponse({"days": ACTIVITY_DAYS, "results": results})
