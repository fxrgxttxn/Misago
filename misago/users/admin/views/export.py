import csv

from django.contrib.auth import get_user_model
from django.http import StreamingHttpResponse
from django.utils import timezone

from ....admin.views.generic import AdminView

User = get_user_model()


class Echo:
    def write(self, value):
        return value


def sanitize_cell(value):
    # Prevent spreadsheet formula injection
    if isinstance(value, str) and value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


class ExportUsersCSV(AdminView):
    def get(self, request):
        writer = csv.writer(Echo())
        queryset = User.objects.order_by("id").values_list(
            "id", "username", "email", "posts", "threads", "last_posted_at"
        )

        def rows():
            yield writer.writerow(
                ["id", "username", "email", "posts", "threads", "last_activity"]
            )
            for pk, username, email, posts, threads, last_posted_at in queryset.iterator():
                yield writer.writerow(
                    [
                        pk,
                        sanitize_cell(username),
                        sanitize_cell(email),
                        posts,
                        threads,
                        last_posted_at.isoformat() if last_posted_at else "",
                    ]
                )

        filename = "users-%s.csv" % timezone.now().strftime("%Y%m%d-%H%M%S")
        response = StreamingHttpResponse(rows(), content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="%s"' % filename
        return response
