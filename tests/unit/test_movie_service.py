"""Testes de unidade do MovieService (RF04, RF05, RF06, RF07).

O banco (Prisma) é substituído por um mock: cada teste define o que as
consultas devolvem e verifica quais operações foram (ou não) executadas.
"""
import pytest

MOVIE_SERVICE = "movie/movie.service:MovieService"
DTO = {"title": "Matrix", "overview": "Ficção", "homepage": "", "imgUrl": "", "genre": "action"}
OWNED = {"id": 10, "userId": 1, **DTO}
NOT_ALLOWED = [
    pytest.param(None, id="filme-inexistente"),
    pytest.param({**OWNED, "userId": 99}, id="filme-de-outro-usuario"),
]


def movies(unit, method, args, mocks=None):
    return unit.call(MOVIE_SERVICE, method, args, deps=["prisma"], mocks=mocks)


def test_get_movies_consulta_somente_os_filmes_do_usuario(unit):
    out = movies(unit, "getMovies", [1], {"prisma.movie.findMany": {"resolves": [OWNED]}})

    assert out.result == [OWNED]
    assert out.calls_to("prisma.movie.findMany") == [[{"where": {"userId": 1}}]]


def test_get_movie_by_id_filtra_por_id_e_por_dono(unit):
    out = movies(unit, "getMovieById", [1, 10], {"prisma.movie.findFirst": {"resolves": OWNED}})

    assert out.result == OWNED
    assert out.calls_to("prisma.movie.findFirst") == [[{"where": {"id": 10, "userId": 1}}]]


def test_create_movie_associa_o_filme_ao_usuario_logado(unit):
    out = movies(unit, "createMovie", [1, DTO], {"prisma.movie.create": {"resolves": OWNED}})

    assert out.result == OWNED
    assert out.calls_to("prisma.movie.create") == [[{"data": {"userId": 1, **DTO}}]]


def test_edit_movie_atualiza_quando_o_filme_e_do_usuario(unit):
    changes = {**DTO, "title": "Matrix 2"}
    out = movies(unit, "editMovie", [1, 10, changes], {
        "prisma.movie.findUnique": {"resolves": OWNED},
        "prisma.movie.update": {"resolves": {**OWNED, "title": "Matrix 2"}},
    })

    assert out.result["title"] == "Matrix 2"
    assert out.calls_to("prisma.movie.update") == [[{"where": {"id": 10}, "data": changes}]]


@pytest.mark.parametrize("found", NOT_ALLOWED)
def test_edit_movie_nega_com_403_e_nao_altera(unit, found):
    out = movies(unit, "editMovie", [1, 10, DTO], {"prisma.movie.findUnique": {"resolves": found}})

    assert out.error["name"] == "ForbiddenException"
    assert out.error["message"] == "Access to resources denied"
    assert out.calls_to("prisma.movie.update") == []


def test_delete_movie_remove_quando_o_filme_e_do_usuario(unit):
    out = movies(unit, "deleteMovie", [1, 10], {
        "prisma.movie.findUnique": {"resolves": OWNED},
        "prisma.movie.delete": {"resolves": OWNED},
    })

    assert out.ok
    assert out.calls_to("prisma.movie.delete") == [[{"where": {"id": 10}}]]


@pytest.mark.parametrize("found", NOT_ALLOWED)
def test_delete_movie_nega_com_403_e_nao_remove(unit, found):
    out = movies(unit, "deleteMovie", [1, 10], {"prisma.movie.findUnique": {"resolves": found}})

    assert out.error["status"] == 403
    assert out.calls_to("prisma.movie.delete") == []
