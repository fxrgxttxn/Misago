import csv
import io

from django.urls import reverse


def read_streaming_response(response):
    csv_string = (b"".join(response.streaming_content)).decode()
    return list(csv.reader(io.StringIO(csv_string)))


def test_users_csv_download_returns_csv_with_header_and_users(admin_client, user):
    user.posts = 7
    user.threads = 2
    user.save()

    response = admin_client.post(reverse("misago:admin:users:download"))

    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv"
    assert response["Content-Disposition"].startswith('attachment; filename="users-')

    rows = read_streaming_response(response)
    assert rows[0] == [
        "ID",
        "Username",
        "Email",
        "Posts",
        "Threads",
        "Last activity",
    ]

    user_row = next(row for row in rows[1:] if row[0] == str(user.pk))
    assert user_row[1] == user.username
    assert user_row[2] == user.email
    assert user_row[3] == "7"
    assert user_row[4] == "2"
    assert user_row[5].endswith("Z")


def test_users_csv_download_raises_error_for_get_request(admin_client):
    response = admin_client.get(reverse("misago:admin:users:download"))
    assert response.status_code == 405
