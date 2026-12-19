import pytest
from fastapi.testclient import TestClient

from backend.app.database import Store
from backend.app.main import create_app


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path)
    s.init()
    return s


@pytest.fixture
def login(store):
    def client(role="ADMIN"):
        with store.tx() as t:
            token = t.issue(role)
        return TestClient(
            create_app(store),
            base_url="http://local/api/v1/",
            headers={"authorization": "Bearer " + token},
        )

    return client


@pytest.fixture
def c(login):
    return login()


def post(c, path, **data):
    r = c.post(path, json=data)
    assert r.is_success, r.text
    return r.json()


def seed(c, content="Backups occur on Sundays", **kwargs):
    s = post(c, "sources", label="Example", **kwargs)
    return post(c, "memories", content=content, source_id=s["id"])
