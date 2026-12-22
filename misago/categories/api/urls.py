from django.urls import path

from .stats import categories_stats

urlpatterns = [
    path("categories/stats/", categories_stats, name="categories-stats"),
]
