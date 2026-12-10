"""Fixtures compartilhadas da suíte de API.

Cada teste cria os próprios dados (usuário com e-mail único e filmes),
então os testes são independentes entre si e podem rodar em qualquer ordem.
"""
import os
import uuid

import pytest
import requests

API_URL = os.getenv("API_URL", "http://localhost:3303").rstrip("/")
DEFAULT_PASSWORD = "senha123"


@pytest.fixture(scope="session")
def api():
    """Sessão HTTP com a URL base da API e timeout padrão."""
    session = requests.Session()
    session.headers["Content-Type"] = "application/json"

    class Client:
        url = API_URL

        def request(self, method, path, token=None, **kwargs):
            headers = kwargs.pop("headers", {})
            if token:
                headers["Authorization"] = f"Bearer {token}"
            return session.request(method, f"{API_URL}{path}", headers=headers, timeout=10, **kwargs)

        def get(self, path, **kw):
            return self.request("GET", path, **kw)

        def post(self, path, **kw):
            return self.request("POST", path, **kw)

        def patch(self, path, **kw):
            return self.request("PATCH", path, **kw)

        def delete(self, path, **kw):
            return self.request("DELETE", path, **kw)

    try:
        session.get(API_URL, timeout=5)
    except requests.ConnectionError:
        pytest.exit(f"API não está acessível em {API_URL}. Suba o backend antes (ver README).", returncode=2)
    return Client()


@pytest.fixture
def unique_email():
    return f"api.{uuid.uuid4().hex[:12]}@teste.com"


@pytest.fixture
def user(api, unique_email):
    """Usuário recém-cadastrado: devolve e-mail, senha e token."""
    res = api.post("/auth/signup", json={"email": unique_email, "password": DEFAULT_PASSWORD})
    assert res.status_code == 201, res.text
    return {"email": unique_email, "password": DEFAULT_PASSWORD, "token": res.json()["acces_token"]}


@pytest.fixture
def other_user(api):
    email = f"outro.{uuid.uuid4().hex[:12]}@teste.com"
    res = api.post("/auth/signup", json={"email": email, "password": DEFAULT_PASSWORD})
    assert res.status_code == 201, res.text
    return {"email": email, "token": res.json()["acces_token"]}


def valid_movie(**overrides):
    data = {
        "title": "Matrix",
        "overview": "Um hacker descobre a verdade sobre a realidade.",
        "homepage": "https://www.warnerbros.com/movies/matrix",
        "imgUrl": "https://image.tmdb.org/t/p/w500/matrix.jpg",
        "genre": "action",
    }
    data.update(overrides)
    return data


@pytest.fixture
def movie(api, user):
    """Filme já cadastrado para o usuário da fixture `user`."""
    res = api.post("/movies", token=user["token"], json=valid_movie())
    assert res.status_code == 201, res.text
    return res.json()
