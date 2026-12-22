from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from ....conf.shortcuts import get_dynamic_settings
from ...deletesrecord import record_user_deleted_by_system

User = get_user_model()


class Command(BaseCommand):
    help = (
        "Deletes user accounts that were never confirmed (activated) "
        "and were joined more than N days ago. Reports number of deleted accounts."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "days",
            type=int,
            help="Delete unconfirmed accounts older than this many days.",
        )

    def handle(self, *args, **options):
        days = options["days"]
        if days < 0:
            raise CommandError("Number of days must be a non-negative integer.")

        settings = get_dynamic_settings()
        users_deleted = 0

        joined_on_cutoff = timezone.now() - timedelta(days=days)

        queryset = User.objects.filter(
            requires_activation__gt=User.ACTIVATION_NONE,
            joined_on__lt=joined_on_cutoff,
        )

        for user in queryset.iterator(chunk_size=50):
            user.delete(anonymous_username=settings.anonymous_username)
            record_user_deleted_by_system()
            users_deleted += 1

        self.stdout.write("Deleted unconfirmed user accounts: %s" % users_deleted)
