import ast
import importlib.util
from pathlib import Path

import pytest

import app as website


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(website, "ADMIN_TOKEN", "test-only-secret")
    website.app.config.update(TESTING=True)
    return website.app.test_client()


def test_admin_is_closed_when_token_is_not_configured(monkeypatch):
    monkeypatch.setattr(website, "ADMIN_TOKEN", None)
    response = website.app.test_client().get("/admin")
    assert response.status_code == 404


def test_admin_rejects_query_parameter_token(client):
    response = client.get("/admin?token=test-only-secret")
    assert response.status_code == 404


def test_admin_requires_bearer_header_for_read_and_write(client, monkeypatch):
    response = client.get("/admin", headers={"Authorization": "Bearer wrong"})
    assert response.status_code == 404
    response = client.get("/admin", headers={"Authorization": "Bearer test-only-secret"})
    assert response.status_code == 200


def test_export_has_no_literal_db_credentials_and_requires_database_url(capsys, monkeypatch):
    source_path = Path(__file__).parents[1] / "export_static.py"
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    assignments = [node for node in ast.walk(tree) if isinstance(node, (ast.Assign, ast.AnnAssign))]
    for assignment in assignments:
        value = assignment.value
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            targets = assignment.targets if isinstance(assignment, ast.Assign) else [assignment.target]
            assert not any(isinstance(target, ast.Name) and target.id in {"DB_PASS", "DB_USER", "DB_HOST", "DB_NAME"}
                           for target in targets)

    import export_static
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert export_static.export_site() == 1
    output = capsys.readouterr().out
    assert "required" in output.lower()
    assert "test-only-secret" not in output


def test_database_failure_log_does_not_echo_connection_exception(monkeypatch, caplog):
    def fail(*args, **kwargs):
        raise RuntimeError("postgres://user:secret@example.invalid/db")

    monkeypatch.setattr(website, "get_db_connection", fail)
    assert website.fetch_posts() == []
    assert "secret" not in caplog.text
