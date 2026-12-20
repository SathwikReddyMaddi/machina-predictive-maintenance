import numpy as np
import pytest

import app
from engine import failure, features, health


def test_rotation():
    server = app.create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with server.app_context():
        app.db.create_all()
    c = server.test_client()
    assert (
        c.post(
            "/api/auth/register",
            json={"email": "session@example.org", "password": "refresh-test-only"},
        ).status_code
        == 200
    )
    path = "/api/refresh"
    old = c.get_cookie("refresh_token_cookie", path=path).value
    headers = {"X-CSRF-TOKEN": c.get_cookie("csrf_refresh_token").value}
    assert c.post(path).status_code == 401
    assert c.post(path, headers=headers).status_code == 200
    assert c.get_cookie("refresh_token_cookie", path=path).value != old
    assert c.get("/api/fleet").status_code == 200
    c.set_cookie("refresh_token_cookie", old, path=path)
    assert c.post(path, headers=headers).status_code == 401


@pytest.mark.parametrize(
    "n,status",
    [
        (0, "Critical"),
        (15, "Critical"),
        (16, "Warning"),
        (30, "Warning"),
        (31, "Healthy"),
    ],
)
def test_status(n, status):
    assert health(n) == status


def test_threshold():
    assert failure(0.5, 0.5) and not failure(0.499, 0.5)


def test_flow():
    server = app.create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with server.app_context():
        app.db.create_all()
    c = server.test_client()
    assert c.get("/api/fleet").status_code == 401
    for email in ["one@example.org", "two@example.org"]:
        assert (
            c.post(
                "/api/auth/register",
                json={"email": email, "password": "testing-only-0123"},
            ).status_code
            == 200
        )
        headers = {"X-CSRF-TOKEN": c.get_cookie("csrf_access_token").value}
        if email.startswith("two"):
            assert c.get("/api/assets/1").status_code == 403
            break

        def post(path, headers=headers, **kw):
            return c.post("/api/" + path, headers=headers, **kw)

        assert c.post("/api/assets", json={"name": "Jet"}).status_code == 401
        assert post("assets", json={"name": "Jet"}).status_code == 200
        x = np.load("data/train.npy")
        x = x[x[:, 0] == 1]
        assert np.allclose(features(x, app.bundle)[:30], features(x[:30], app.bundle))
        assert post("assets/1", json={"rows": x[:5].tolist()}).status_code == 200
        assert post("assets/1", data="bad").status_code == 400
        assert (
            post(
                "assets/1", data="\n".join(",".join(map(str, row)) for row in x[5:])
            ).status_code
            == 200
        )
        assert c.get("/api/fleet").json["events"]
        assert post("orders/1", json={"title": "Inspect"}).status_code == 200
        for event in c.get("/api/fleet").json["events"]:
            assert post("events/" + str(event["id"])).status_code == 200
        assert post("logout").status_code == 200
        assert c.get("/api/fleet").status_code == 401
