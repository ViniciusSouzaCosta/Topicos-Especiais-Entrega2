"""Testes de unidade de JwtStrategy, UserService e dos controllers (RF01–RF07)."""
import pytest

JWT_STRATEGY = "auth/strategy/jwt.strategy:JwtStrategy"
USER_SERVICE = "user/user.service:UserService"
AUTH_CONTROLLER = "auth/auth.controller:AuthController"
MOVIE_CONTROLLER = "movie/movie.controller:MovieController"

CONFIG = {"config.get": {"returns": "segredo-de-teste"}}


# ---------------------------------------------------------------- JwtStrategy

def test_jwt_strategy_carrega_usuario_do_token_sem_o_hash_da_senha(unit):
    stored = {"id": 3, "email": "ana@teste.com", "password": "hash"}
    out = unit.call(JWT_STRATEGY, "validate", [{"sub": 3, "email": "ana@teste.com"}], deps=["config", "prisma"],
                    mocks={**CONFIG, "prisma.user.findUnique": {"resolves": stored}})

    assert out.calls_to("config.get") == [["JWT_SECRET"]]
    assert out.calls_to("prisma.user.findUnique") == [[{"where": {"id": 3}}]]
    assert out.result == {"id": 3, "email": "ana@teste.com"}


@pytest.mark.xfail(reason="BUG-006: token de usuário que não existe mais gera TypeError (500) em vez de 401", strict=True)
def test_jwt_strategy_token_de_usuario_removido_resulta_em_401(unit):
    out = unit.call(JWT_STRATEGY, "validate", [{"sub": 404, "email": "sumiu@teste.com"}], deps=["config", "prisma"],
                    mocks={**CONFIG, "prisma.user.findUnique": {"resolves": None}})

    assert out.error["name"] == "UnauthorizedException"


# ---------------------------------------------------------------- UserService

def test_user_service_edit_user_atualiza_e_nunca_devolve_a_senha(unit):
    updated = {"id": 1, "email": "ana@teste.com", "firstName": "Ana", "password": "hash"}
    out = unit.call(USER_SERVICE, "editUser", [1, {"firstName": "Ana"}], deps=["prisma"],
                    mocks={"prisma.user.update": {"resolves": updated}})

    assert out.calls_to("prisma.user.update") == [[{"where": {"id": 1}, "data": {"firstName": "Ana"}}]]
    assert out.result == {"id": 1, "email": "ana@teste.com", "firstName": "Ana"}


# ---------------------------------------------------------------- Controllers

@pytest.mark.parametrize("method", ["signup", "signin"])
def test_auth_controller_delega_ao_auth_service(unit, method):
    dto = {"email": "ana@teste.com", "password": "senha123"}
    out = unit.call(AUTH_CONTROLLER, method, [dto], deps=["authService"],
                    mocks={f"authService.{method}": {"resolves": {"acces_token": "t"}}})

    assert out.result == {"acces_token": "t"}
    assert out.calls_to(f"authService.{method}") == [[dto]]


@pytest.mark.parametrize("method,args", [
    ("getMovies", [1]),
    ("getMovieById", [1, 10]),
    ("createMovie", [1, {"title": "Matrix", "genre": "action"}]),
    ("editMovie", [1, 10, {"title": "Matrix 2", "genre": "drama"}]),
    ("deleteMovie", [1, 10]),
])
def test_movie_controller_repassa_o_usuario_logado_ao_servico(unit, method, args):
    out = unit.call(MOVIE_CONTROLLER, method, args, deps=["movieService"],
                    mocks={f"movieService.{method}": {"returns": "ok"}})

    assert out.result == "ok"
    assert out.calls_to(f"movieService.{method}") == [args]
