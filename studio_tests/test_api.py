from fastapi.testclient import TestClient
from studio.api import app


def test_review():
    with TestClient(app, headers={"X-Inkflow": "studio"}) as c:
        d = c.post("/api/diagrams", json={"demo": "parity"}).json()
        url = "/api/diagrams/" + d["id"]
        assert c.post("/api/export", json=d).status_code == 422
        saved = c.patch(url, json={**d, "reviewed": True}).json()
        assert c.patch(url, json=d).status_code == 409
        assert c.post("/api/trace", json={**saved, "inputs": {"n": 7}}).json()[
            "output"
        ] == ["odd"]
        assert "def run" in c.post("/api/export", json=saved).text
        assert c.delete(url).is_success
        assert c.get(url).status_code == 404
