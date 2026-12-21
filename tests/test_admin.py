AUTH = {"authorization": "Bearer secret-token-123"}


def _seed(client, payload, n=3):
    for i in range(n):
        client.post("/api/contact", json_body={**payload, "name": f"Personne {i}"})


def test_admin_requires_token(client):
    assert client.get("/api/admin/requests").status == 401
    assert client.get("/api/admin/requests", headers={"authorization": "Bearer faux"}).status == 401
    assert client.get("/api/admin/requests", headers={"authorization": "Basic secret-token-123"}).status == 401


def test_admin_lists_newest_first(client, valid_payload):
    _seed(client, valid_payload)
    r = client.get("/api/admin/requests", headers=AUTH)
    assert r.status == 200
    assert [i["name"] for i in r.json_data["items"]] == ["Personne 2", "Personne 1", "Personne 0"]


def test_admin_pagination(client, valid_payload):
    _seed(client, valid_payload)
    r = client.get("/api/admin/requests", headers=AUTH, query="limit=1&offset=1")
    assert [i["name"] for i in r.json_data["items"]] == ["Personne 1"]
    assert client.get("/api/admin/requests", headers=AUTH, query="limit=9999").status == 400
    assert client.get("/api/admin/requests", headers=AUTH, query="limit=abc").status == 400


def test_admin_erasure(client, valid_payload):
    _seed(client, valid_payload, 1)
    assert client.delete("/api/admin/requests/1", headers=AUTH).status == 200
    assert client.delete("/api/admin/requests/1", headers=AUTH).status == 404
    assert client.get("/api/admin/requests", headers=AUTH).json_data["items"] == []
    assert client.delete("/api/admin/requests/1").status == 401


def test_admin_disabled_without_token(tmp_path):
    from orchestris_api.app import create_app
    from orchestris_api.config import Settings
    from tests.conftest import ASGIClient

    c = ASGIClient(create_app(Settings(database_path=str(tmp_path / "x.db"))))
    assert c.get("/api/admin/requests", headers=AUTH).status == 404


def test_retention_purge(app, valid_payload):
    from orchestris_api.schemas import ContactRequest

    db = app.state.db
    db.insert(ContactRequest(**valid_payload))
    assert db.purge_older_than(730) == 0
    assert db.purge_older_than(-1) == 1
    assert db.list() == []
