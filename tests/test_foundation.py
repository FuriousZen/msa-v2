import pytest
from django.db import connection


def test_index(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.content == b"Midwest Solar Analytics"


@pytest.mark.django_db
def test_postgres_migrations():
    assert connection.vendor == "postgresql"
    assert "auth_user" in connection.introspection.table_names()
