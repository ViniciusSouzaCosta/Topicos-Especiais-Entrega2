"""Testes de API do gerenciamento de filmes do usuário.

Endpoints cobertos:
  GET    /movies       (RF04/RF07)
  GET    /movies/:id   (RF04)
  POST   /movies       (RF04)
  PATCH  /movies/:id   (RF05)
  DELETE /movies/:id   (RF06)
"""
import pytest

from conftest import valid_movie


def _ids(res):
    return [m["id"] for m in res.json()]


# ---------------------------------------------------------------- POST /movies

@pytest.mark.ct("CT14")
def test_api13_criar_filme_valido_retorna_201_e_aparece_na_lista(api, user):
    payload = valid_movie(title="Interestelar", genre="drama")

    res = api.post("/movies", token=user["token"], json=payload)

    assert res.status_code == 201
    created = res.json()
    for field, value in payload.items():
        assert created[field] == value
    assert isinstance(created["id"], int)
    assert created["id"] in _ids(api.get("/movies", token=user["token"]))


@pytest.mark.ct("CT15")
def test_api14_criar_filme_com_titulo_vazio_retorna_400(api, user):
    res = api.post("/movies", token=user["token"], json=valid_movie(title=""))

    assert res.status_code == 400
    assert "title should not be empty" in res.json()["message"]
    assert api.get("/movies", token=user["token"]).json() == []


@pytest.mark.ct("RF04")
@pytest.mark.xfail(reason="BUG-003: homepage/imgUrl são opcionais no DTO mas obrigatórios no banco (500)", strict=True)
def test_api15_criar_filme_sem_campos_opcionais_retorna_201(api, user):
    res = api.post("/movies", token=user["token"], json={"title": "Matrix", "genre": "action"})

    assert res.status_code == 201


# ---------------------------------------------------------------- GET /movies e /movies/:id

@pytest.mark.ct("RF04")
def test_api16_buscar_filme_por_id_retorna_os_dados_salvos(api, user, movie):
    res = api.get(f"/movies/{movie['id']}", token=user["token"])

    assert res.status_code == 200
    assert res.json()["title"] == movie["title"]
    assert res.json()["genre"] == movie["genre"]


@pytest.mark.ct("RF04")
@pytest.mark.xfail(reason="BUG-004: filme inexistente devolve 200 com corpo vazio em vez de 404", strict=True)
def test_api17_buscar_filme_inexistente_retorna_404(api, user):
    res = api.get("/movies/999999", token=user["token"])

    assert res.status_code == 404


@pytest.mark.ct("RF04")
def test_api18_buscar_filme_com_id_nao_numerico_retorna_400(api, user):
    res = api.get("/movies/abc", token=user["token"])

    assert res.status_code == 400
    assert "numeric string is expected" in res.json()["message"]


@pytest.mark.ct("RF07")
def test_api19_lista_mostra_somente_filmes_do_proprio_usuario(api, user, movie, other_user):
    res = api.get("/movies", token=other_user["token"])

    assert res.status_code == 200
    assert movie["id"] not in _ids(res)


# ---------------------------------------------------------------- PATCH /movies/:id

@pytest.mark.ct("CT16")
def test_api20_editar_filme_com_dados_validos_persiste_alteracao(api, user, movie):
    changes = valid_movie(title="Matrix Reloaded", genre="drama")

    res = api.patch(f"/movies/{movie['id']}", token=user["token"], json=changes)

    assert res.status_code == 200
    assert res.json()["title"] == "Matrix Reloaded"
    stored = api.get(f"/movies/{movie['id']}", token=user["token"]).json()
    assert stored["title"] == "Matrix Reloaded"
    assert stored["genre"] == "drama"


@pytest.mark.ct("CT17")
def test_api21_editar_filme_removendo_titulo_retorna_400_e_nao_altera(api, user, movie):
    res = api.patch(f"/movies/{movie['id']}", token=user["token"], json=valid_movie(title=""))

    assert res.status_code == 400
    assert "title should not be empty" in res.json()["message"]
    assert api.get(f"/movies/{movie['id']}", token=user["token"]).json()["title"] == movie["title"]


@pytest.mark.ct("RF05")
def test_api22_editar_filme_de_outro_usuario_retorna_403(api, movie, other_user, user):
    res = api.patch(f"/movies/{movie['id']}", token=other_user["token"], json=valid_movie(title="Invasão"))

    assert res.status_code == 403
    assert res.json()["message"] == "Access to resources denied"
    assert api.get(f"/movies/{movie['id']}", token=user["token"]).json()["title"] == movie["title"]


# ---------------------------------------------------------------- DELETE /movies/:id

@pytest.mark.ct("CT18")
def test_api23_remover_filme_retorna_204_e_some_da_lista(api, user, movie):
    res = api.delete(f"/movies/{movie['id']}", token=user["token"])

    assert res.status_code == 204
    assert res.text == ""
    assert movie["id"] not in _ids(api.get("/movies", token=user["token"]))


@pytest.mark.ct("RF06")
def test_api24_remover_filme_de_outro_usuario_retorna_403_e_mantem_filme(api, user, movie, other_user):
    res = api.delete(f"/movies/{movie['id']}", token=other_user["token"])

    assert res.status_code == 403
    assert movie["id"] in _ids(api.get("/movies", token=user["token"]))


# ---------------------------------------------------------------- autenticação (RF07)

@pytest.mark.ct("CT19")
@pytest.mark.parametrize("method,path", [
    ("GET", "/movies"),
    ("GET", "/movies/1"),
    ("POST", "/movies"),
    ("PATCH", "/movies/1"),
    ("DELETE", "/movies/1"),
    ("GET", "/users/me"),
])
def test_api25_rotas_protegidas_sem_token_retornam_401(api, method, path):
    res = api.request(method, path, json=valid_movie())

    assert res.status_code == 401
    assert res.json()["message"] == "Unauthorized"


@pytest.mark.ct("RF07")
def test_api26_token_invalido_retorna_401(api):
    res = api.get("/movies", token="token.falso.invalido")

    assert res.status_code == 401
