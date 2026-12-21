import pytest

from orchestris_api.app import MAX_BODY_BYTES


def test_health(client):
    r = client.get("/health")
    assert r.status == 200 and r.json_data == {"status": "ok"}
    assert r.headers["x-content-type-options"] == "nosniff"


def test_valid_request_is_stored(client, app, valid_payload):
    r = client.post("/api/contact", json_body=valid_payload)
    assert r.status == 201
    assert r.json_data["id"] == 1
    rows = app.state.db.list()
    assert len(rows) == 1 and rows[0].email == "marie@exemple.ca"


def test_values_are_stripped(client, app, valid_payload):
    valid_payload["name"] = "  Marie Tremblay  "
    assert client.post("/api/contact", json_body=valid_payload).status == 201
    assert app.state.db.list()[0].name == "Marie Tremblay"


def test_consent_is_required(client, valid_payload):
    valid_payload["consent"] = False
    r = client.post("/api/contact", json_body=valid_payload)
    assert r.status == 422
    assert r.json_data["details"][0]["field"] == "consent"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("email", "pas-un-courriel"),
        ("email", "a@b@c.ca"),
        ("name", "A"),
        ("message", "court"),
        ("topic", "inconnu"),
        ("phone", "<script>"),
    ],
)
def test_invalid_fields_rejected(client, valid_payload, field, value):
    valid_payload[field] = value
    r = client.post("/api/contact", json_body=valid_payload)
    assert r.status == 422
    assert any(d["field"] == field for d in r.json_data["details"])


def test_errors_never_echo_input(client, valid_payload):
    valid_payload["email"] = "secret-value-xyz"
    r = client.post("/api/contact", json_body=valid_payload)
    assert "secret-value-xyz" not in r.body.decode()


def test_unknown_fields_rejected(client, valid_payload):
    valid_payload["is_admin"] = True
    assert client.post("/api/contact", json_body=valid_payload).status == 422


def test_header_injection_in_email_rejected(client, valid_payload):
    valid_payload["email"] = "a@b.ca\nBcc: x@y.ca"
    assert client.post("/api/contact", json_body=valid_payload).status == 422


def test_invalid_json(client):
    assert client.post("/api/contact", raw=b"{pas du json").status == 400


def test_non_object_json(client):
    assert client.post("/api/contact", raw=b"[1,2,3]").status == 422


def test_payload_too_large(client):
    r = client.post("/api/contact", raw=b"x" * (MAX_BODY_BYTES + 1))
    assert r.status == 413


def test_honeypot_is_silent_and_not_stored(client, app, valid_payload):
    valid_payload["website"] = "http://spam.example"
    r = client.post("/api/contact", json_body=valid_payload)
    assert r.status == 202
    assert app.state.db.list() == []


def test_rate_limit(client, valid_payload):
    codes = [client.post("/api/contact", json_body=valid_payload).status for _ in range(6)]
    assert codes == [201] * 5 + [429]
    last = client.post("/api/contact", json_body=valid_payload)
    assert int(last.headers["retry-after"]) > 0


def test_rate_limit_is_per_ip(app, valid_payload):
    from tests.conftest import ASGIClient

    a, b = ASGIClient(app, "198.51.100.1"), ASGIClient(app, "198.51.100.2")
    for _ in range(5):
        a.post("/api/contact", json_body=valid_payload)
    assert a.post("/api/contact", json_body=valid_payload).status == 429
    assert b.post("/api/contact", json_body=valid_payload).status == 201


def test_get_not_allowed_on_contact(client):
    assert client.get("/api/contact").status == 405


def test_cors_only_for_allowed_origin(client):
    ok = client.request(
        "OPTIONS", "/api/contact",
        headers={"origin": "https://site.exemple", "access-control-request-method": "POST"},
    )
    assert ok.headers.get("access-control-allow-origin") == "https://site.exemple"
    bad = client.request(
        "OPTIONS", "/api/contact",
        headers={"origin": "https://evil.example", "access-control-request-method": "POST"},
    )
    assert "access-control-allow-origin" not in bad.headers
