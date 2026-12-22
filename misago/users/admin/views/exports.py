import csv

from django.http import HttpRequest, StreamingHttpResponse
from django.utils import timezone

from ....admin.views import generic
from ....core.utils import slugify
from .users import UserAdmin


class EchoBuffer:
    def write(self, value: str) -> str:
        return value


class UsersCSVDownload(UserAdmin, generic.AdminView):
    def post(self, request: HttpRequest) -> StreamingHttpResponse:
        filename = self.get_filename()
        queryset = self.get_queryset()

        csv_writer = csv.writer(EchoBuffer())

        def generate_csv():
            yield csv_writer.writerow(
                [
                    "ID",
                    "Username",
                    "Email",
                    "Posts",
                    "Threads",
                    "Last activity",
                ]
            )

            for user_id, username, email, posts, threads, last_click in queryset:
                yield csv_writer.writerow(
                    [
                        user_id,
                        username,
                        email,
                        posts,
                        threads,
                        (
                            last_click.strftime("%Y-%m-%dT%H:%M:%SZ")
                            if last_click
                            else ""
                        ),
                    ]
                )

        response = StreamingHttpResponse(
            generate_csv(),
            content_type="text/csv",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'

        return response

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .order_by("id")
            .values_list(
                "id",
                "username",
                "email",
                "posts",
                "threads",
                "online_tracker__last_click",
            )
            .iterator(chunk_size=100)
        )

    def get_filename(self) -> str:
        timestamp = slugify(timezone.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
        return f"users-{timestamp}.csv"
