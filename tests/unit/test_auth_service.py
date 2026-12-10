"""Testes de unidade do AuthService (RF01, RF02).

Dependências substituídas por mocks: prisma (banco), jwt (JwtService) e
config (ConfigService). O argon2 é substituído por um stub previsível:
hash("x") = "hashed:x".
"""
AUTH_SERVICE = "auth/auth.service:AuthService"
DEPS = ["prisma", "jwt", "config"]
BASE_MOCKS = {
    "jwt.signAsync": {"resolves": "jwt.token.assinado"},
    "config.get": {"returns": "segredo-de-teste"},
}
CREDENTIALS = {"email": "ana@teste.com", "password": "senha123"}


def auth(unit, method, args, **mocks):
    return unit.call(AUTH_SERVICE, method, args, deps=DEPS, mocks={**BASE_MOCKS, **mocks})


# ---------------------------------------------------------------- signup

def test_signup_grava_hash_da_senha_e_devolve_token(unit):
    out = auth(unit, "signup", [CREDENTIALS], **{"prisma.user.create": {"resolves": {"id": 7, "email": "ana@teste.com"}}})

    assert out.ok
    assert out.calls_to("argon.hash") == [["senha123"]]
    assert out.calls_to("prisma.user.create") == [[{"data": {"email": "ana@teste.com", "password": "hashed:senha123"}}]]
    assert out.result == {"acces_token": "jwt.token.assinado", "email": "ana@teste.com"}


def test_signup_email_duplicado_vira_403_credentials_taken(unit):
    out = auth(unit, "signup", [CREDENTIALS], **{"prisma.user.create": {"rejects": {"code": "P2002"}}})

    assert not out.ok
    assert out.error["name"] == "ForbiddenException"
    assert out.error["status"] == 403
    assert out.error["message"] == "Credentials taken"


def test_signup_repassa_erro_inesperado_do_banco_sem_mascarar(unit):
    out = auth(unit, "signup", [CREDENTIALS], **{"prisma.user.create": {"rejects": {"message": "conexão recusada"}}})

    assert not out.ok
    assert out.error["name"] == "Error"
    assert out.error["message"] == "conexão recusada"
    assert out.calls_to("jwt.signAsync") == []


# ---------------------------------------------------------------- signin

def test_signin_com_senha_correta_devolve_token(unit):
    stored = {"id": 7, "email": "ana@teste.com", "password": "hashed:senha123"}
    out = auth(unit, "signin", [CREDENTIALS], **{"prisma.user.findUnique": {"resolves": stored}})

    assert out.ok
    assert out.calls_to("prisma.user.findUnique") == [[{"where": {"email": "ana@teste.com"}}]]
    assert out.calls_to("argon.verify") == [["hashed:senha123", "senha123"]]
    assert out.result["acces_token"] == "jwt.token.assinado"


def test_signin_usuario_inexistente_vira_403_sem_verificar_senha(unit):
    out = auth(unit, "signin", [CREDENTIALS], **{"prisma.user.findUnique": {"resolves": None}})

    assert not out.ok
    assert out.error["status"] == 403
    assert out.error["message"] == "Credentials incorrect"
    assert out.calls_to("argon.verify") == []


def test_signin_senha_incorreta_tem_a_mesma_mensagem_e_nao_emite_token(unit):
    stored = {"id": 7, "email": "ana@teste.com", "password": "hashed:senha123"}
    out = auth(unit, "signin", [{**CREDENTIALS, "password": "errada"}], **{"prisma.user.findUnique": {"resolves": stored}})

    assert not out.ok
    assert out.error["status"] == 403
    assert out.error["message"] == "Credentials incorrect"  # não revela se o e-mail existe
    assert out.calls_to("jwt.signAsync") == []


# ---------------------------------------------------------------- signToken

def test_sign_token_usa_segredo_da_configuracao_e_validade_de_120_min(unit):
    out = auth(unit, "signToken", [7, "ana@teste.com"])

    assert out.ok
    assert out.calls_to("config.get") == [["JWT_SECRET"]]
    assert out.calls_to("jwt.signAsync") == [
        [{"sub": 7, "email": "ana@teste.com"}, {"expiresIn": "120m", "secret": "segredo-de-teste"}]
    ]
