from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from ....conf.shortcuts import get_dynamic_settings
from ...deletesrecord import record_user_deleted_by_system

User = get_user_model()


def positive_int(value):
    try:
        number = int(value)
    except ValueError:
        raise CommandError("days must be a positive integer.")
    if number < 1:
        raise CommandError("days must be a positive integer.")
    return number


class Command(BaseCommand):
    help = "Deletes unconfirmed user accounts older than given number of days."

    def add_arguments(self, parser):
        parser.add_argument(
            "days",
            type=positive_int,
            help="Delete unconfirmed accounts created more than this many days ago.",
        )

    def handle(self, *args, **options):
        settings = get_dynamic_settings()
        cutoff = timezone.now() - timedelta(days=options["days"])

        queryset = User.objects.filter(
            requires_activation__gt=User.ACTIVATION_NONE,
            joined_on__lt=cutoff,
        )

        users_deleted = 0
        for user in queryset.iterator(chunk_size=50):
            user.delete(anonymous_username=settings.anonymous_username)
            record_user_deleted_by_system()
            users_deleted += 1

        self.stdout.write("Deleted unconfirmed user accounts: %s" % users_deleted)
