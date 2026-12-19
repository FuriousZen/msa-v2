import pytest
from django.db import connection


@pytest.mark.django_db
def test_login_required(client):
    assert client.get("/").status_code == 302
    assert client.get("/login/").status_code == 200


@pytest.mark.django_db
def test_postgres_migrations():
    assert connection.vendor == "postgresql"
    assert "auth_user" in connection.introspection.table_names()
