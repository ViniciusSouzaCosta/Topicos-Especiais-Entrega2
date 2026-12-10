"""Testes de API do módulo de autenticação.

Endpoints cobertos:
  POST /auth/signup  (RF01)
  POST /auth/signin  (RF02)
  GET  /users/me     (RF07 - usado para validar o token emitido)
"""
import pytest

from conftest import DEFAULT_PASSWORD


def _messages(res):
    msg = res.json().get("message")
    return msg if isinstance(msg, list) else [msg]


# ---------------------------------------------------------------- POST /auth/signup

@pytest.mark.ct("CT01")
def test_api01_signup_dados_validos_retorna_201_e_token(api, unique_email):
    res = api.post("/auth/signup", json={"email": unique_email, "password": DEFAULT_PASSWORD})

    assert res.status_code == 201
    body = res.json()
    assert body["email"] == unique_email
    assert len(body["acces_token"].split(".")) == 3, "token deve ser um JWT (header.payload.assinatura)"


@pytest.mark.ct("CT02")
def test_api02_signup_email_invalido_retorna_400(api):
    res = api.post("/auth/signup", json={"email": "usuario.com", "password": DEFAULT_PASSWORD})

    assert res.status_code == 400
    assert "email must be an email" in _messages(res)


@pytest.mark.ct("CT03")
@pytest.mark.xfail(reason="BUG-001: a API aceita senha com menos de 6 caracteres", strict=True)
def test_api03_signup_senha_com_5_caracteres_deve_ser_rejeitada(api, unique_email):
    res = api.post("/auth/signup", json={"email": unique_email, "password": "abc12"})

    assert res.status_code == 400


@pytest.mark.ct("CT04")
def test_api04_signup_senha_com_6_caracteres_e_aceita(api, unique_email):
    res = api.post("/auth/signup", json={"email": unique_email, "password": "abc123"})

    assert res.status_code == 201
    assert res.json()["email"] == unique_email


@pytest.mark.ct("CT05")
def test_api05_signup_campos_vazios_retorna_400_com_mensagens(api):
    res = api.post("/auth/signup", json={"email": "", "password": ""})

    assert res.status_code == 400
    messages = _messages(res)
    assert "email should not be empty" in messages
    assert "password should not be empty" in messages


@pytest.mark.ct("RF01")
def test_api06_signup_email_duplicado_retorna_403(api, user):
    res = api.post("/auth/signup", json={"email": user["email"], "password": DEFAULT_PASSWORD})

    assert res.status_code == 403
    assert res.json()["message"] == "Credentials taken"


@pytest.mark.ct("RF01")
@pytest.mark.xfail(reason="BUG-002: nome e sobrenome enviados no cadastro são descartados", strict=True)
def test_api07_signup_salva_nome_e_sobrenome(api, unique_email):
    payload = {"email": unique_email, "password": DEFAULT_PASSWORD, "firstName": "Ana", "lastName": "Souza"}
    token = api.post("/auth/signup", json=payload).json()["acces_token"]

    me = api.get("/users/me", token=token).json()

    assert me["firstName"] == "Ana"
    assert me["lastName"] == "Souza"


# ---------------------------------------------------------------- POST /auth/signin

@pytest.mark.ct("CT06")
def test_api08_signin_credenciais_validas_retorna_200_e_token_funcional(api, user):
    res = api.post("/auth/signin", json={"email": user["email"], "password": user["password"]})

    assert res.status_code == 200
    token = res.json()["acces_token"]
    me = api.get("/users/me", token=token)
    assert me.status_code == 200
    assert me.json()["email"] == user["email"]


@pytest.mark.ct("CT07")
def test_api09_signin_senha_incorreta_retorna_403(api, user):
    res = api.post("/auth/signin", json={"email": user["email"], "password": "senhaErrada"})

    assert res.status_code == 403
    assert res.json()["message"] == "Credentials incorrect"
    assert "acces_token" not in res.json()


@pytest.mark.ct("CT08")
def test_api10_signin_usuario_inexistente_retorna_403(api, unique_email):
    res = api.post("/auth/signin", json={"email": unique_email, "password": DEFAULT_PASSWORD})

    assert res.status_code == 403
    assert res.json()["message"] == "Credentials incorrect"


@pytest.mark.ct("CT09")
def test_api11_signin_campos_vazios_retorna_400(api):
    res = api.post("/auth/signin", json={"email": "", "password": ""})

    assert res.status_code == 400
    messages = _messages(res)
    assert "email should not be empty" in messages
    assert "password should not be empty" in messages


# ---------------------------------------------------------------- GET /users/me

@pytest.mark.ct("RF07")
def test_api12_users_me_nao_expoe_hash_da_senha(api, user):
    res = api.get("/users/me", token=user["token"])

    assert res.status_code == 200
    assert res.json()["email"] == user["email"]
    assert "password" not in res.json()
