from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone

from ..management.commands import deleteunconfirmedusers
from ..models import DeletedUser
from ..test import create_test_user

User = get_user_model()


class DeleteUnconfirmedUsersTests(TestCase):
    def setUp(self):
        self.user = create_test_user("User", "user@example.com")

    def run_command(self, *args):
        out = StringIO()
        call_command(deleteunconfirmedusers.Command(), *args, stdout=out)
        return out.getvalue().splitlines()[0].strip()

    def test_delete_user_activation_user(self):
        """deletes user that didn't confirm account within given days"""
        self.user.joined_on = timezone.now() - timedelta(days=3)
        self.user.requires_activation = User.ACTIVATION_USER
        self.user.save()

        output = self.run_command("2")
        self.assertEqual(output, "Deleted unconfirmed user accounts: 1")

        with self.assertRaises(User.DoesNotExist):
            self.user.refresh_from_db()

    def test_delete_user_activation_admin(self):
        """deletes user that wasn't activated by admin within given days"""
        self.user.joined_on = timezone.now() - timedelta(days=3)
        self.user.requires_activation = User.ACTIVATION_ADMIN
        self.user.save()

        output = self.run_command("2")
        self.assertEqual(output, "Deleted unconfirmed user accounts: 1")

        with self.assertRaises(User.DoesNotExist):
            self.user.refresh_from_db()

    def test_deletion_is_recorded(self):
        """deletion of unconfirmed user is recorded as done by system"""
        self.user.joined_on = timezone.now() - timedelta(days=3)
        self.user.requires_activation = User.ACTIVATION_USER
        self.user.save()

        self.run_command("2")

        DeletedUser.objects.get(deleted_by=DeletedUser.DELETED_BY_SYSTEM)

    def test_skip_new_unconfirmed_user(self):
        """skips unconfirmed user that is too new"""
        self.user.joined_on = timezone.now() - timedelta(days=1)
        self.user.requires_activation = User.ACTIVATION_USER
        self.user.save()

        output = self.run_command("2")
        self.assertEqual(output, "Deleted unconfirmed user accounts: 0")

        self.user.refresh_from_db()

    def test_skip_active_user(self):
        """skips active user, even if they are old"""
        self.user.joined_on = timezone.now() - timedelta(days=30)
        self.user.save()

        output = self.run_command("2")
        self.assertEqual(output, "Deleted unconfirmed user accounts: 0")

        self.user.refresh_from_db()

    def test_zero_days_deletes_all_unconfirmed(self):
        """zero days deletes unconfirmed users joined before now"""
        self.user.joined_on = timezone.now() - timedelta(seconds=5)
        self.user.requires_activation = User.ACTIVATION_USER
        self.user.save()

        output = self.run_command("0")
        self.assertEqual(output, "Deleted unconfirmed user accounts: 1")

    def test_negative_days_raises_error(self):
        """negative number of days is rejected"""
        with self.assertRaises(CommandError):
            self.run_command("-1")
