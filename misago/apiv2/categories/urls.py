from django.urls import path

from .views import categories_activity

urlpatterns = [
    path(
        "categories/activity/",
        categories_activity,
        name="categories-activity",
    ),
]
