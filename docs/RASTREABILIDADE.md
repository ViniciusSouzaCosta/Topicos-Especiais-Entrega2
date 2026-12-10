# Rastreabilidade: teste automatizado → caso de teste manual / requisito

Os casos manuais (CT01–CT20) e os requisitos (RF01–RF07) são os da Entrega 1 (`docs/TEST_PLAN.md`).
Quando o teste automatizado é novo, a coluna "Origem" aponta o requisito. A coluna "Resultado" é a da última execução registrada em `evidencias/`.

Legenda do resultado: **Passou** · **Falha esperada** = o teste está correto e falha porque o defeito indicado ainda existe (marcado com `xfail` no pytest ou `test.fail` no Playwright; se o defeito for corrigido, o teste passa a acusar e a marcação deve ser removida).

## Testes de interface (Playwright) — `tests/ui/tests/`

| ID | Teste | Arquivo | Origem | Técnica | Resultado |
|---|---|---|---|---|---|
| UI-01 | Cadastro válido leva ao login e a conta funciona | 01-cadastro.spec.ts | CT01 (RF01) | Particionamento | Passou |
| UI-02 | E-mail sem arroba é barrado sem enviar requisição | 01-cadastro.spec.ts | CT02 (RF01) | Particionamento | Passou |
| UI-03 | Senha com 5 caracteres deve ser recusada | 01-cadastro.spec.ts | CT03 (RF01) | Valor limite | Falha esperada — BUG-001 |
| UI-04 | Senha com 6 caracteres é aceita | 01-cadastro.spec.ts | CT04 (RF01) | Valor limite | Passou |
| UI-05 | Campos vazios exibem erros de validação | 01-cadastro.spec.ts | CT05 (RF01) | Particionamento | Passou |
| UI-06 | Login válido autentica e mostra o usuário | 02-login.spec.ts | CT06 (RF02) | Tabela de decisão | Passou |
| UI-07 | Senha incorreta → erro 403 | 02-login.spec.ts | CT07 (RF02) | Tabela de decisão | Passou |
| UI-08 | Usuário inexistente → erro 403 | 02-login.spec.ts | CT08 (RF02) | Tabela de decisão | Passou |
| UI-09 | Login com campos vazios → erro 400 | 02-login.spec.ts | CT09 (RF02) | Particionamento | Passou |
| UI-10 | Adicionar filme válido o exibe na lista | 03-filmes.spec.ts | CT14 (RF04) | Particionamento | Passou |
| UI-11 | Adicionar filme sem título → erro | 03-filmes.spec.ts | CT15 (RF04) | Particionamento | Passou |
| UI-12 | Editar filme atualiza a lista | 03-filmes.spec.ts | CT16 (RF05) | Tabela de decisão | Passou |
| UI-13 | Editar removendo título → erro, filme mantido | 03-filmes.spec.ts | CT17 (RF05) | Tabela de decisão | Passou |
| UI-14 | Remover filme após confirmação | 03-filmes.spec.ts | CT18 (RF06) | Transição de estados | Passou |
| UI-15 | Busca por termo existente lista os filmes (TMDB mockado) | 04-busca-tmdb.spec.ts | CT10 (RF03) | Particionamento | Passou |
| UI-16 | Busca vazia sem resultados nem erro | 04-busca-tmdb.spec.ts | CT11 (RF03) | Particionamento | Passou |
| UI-17 | Termo inexistente → lista vazia sem erro | 04-busca-tmdb.spec.ts | CT12 (RF03) | Particionamento | Passou |
| UI-18 | Termo com 101 caracteres é tratado | 04-busca-tmdb.spec.ts | CT13 (RF03) | Valor limite | Passou |
| UI-19 | Filme do TMDB adicionado aos favoritos | 04-busca-tmdb.spec.ts | CT10 + CT14 (RF03/RF04) | Particionamento | Passou |
| UI-20 | Gênero do TMDB vem preenchido ao adicionar | 04-busca-tmdb.spec.ts | Novo — RF03/RF04 | Particionamento | Falha esperada — BUG-005 |
| UI-21 | Falha do TMDB (401) é exibida ao usuário | 04-busca-tmdb.spec.ts | Novo — RF03 | Particionamento (cenário de erro) | Passou |
| UI-22 | Rota protegida redireciona e volta após login | 05-autenticacao.spec.ts | CT19 (RF07) | Transição de estados | Passou |
| UI-23 | Token expirado = não autenticado | 05-autenticacao.spec.ts | CT19 (RF07) | Transição de estados | Passou |
| UI-24 | Logout encerra a sessão | 05-autenticacao.spec.ts | CT20 (RF07) | Transição de estados | Passou |

## Testes de API (pytest + requests) — `tests/api/`

| ID | Endpoint | Teste | Origem | Resultado |
|---|---|---|---|---|
| API-01 | POST /auth/signup | Dados válidos → 201 + JWT | CT01 (RF01) | Passou |
| API-02 | POST /auth/signup | E-mail inválido → 400 | CT02 (RF01) | Passou |
| API-03 | POST /auth/signup | Senha com 5 caracteres → 400 | CT03 (RF01) | Falha esperada — BUG-001 |
| API-04 | POST /auth/signup | Senha com 6 caracteres → 201 | CT04 (RF01) | Passou |
| API-05 | POST /auth/signup | Campos vazios → 400 com mensagens | CT05 (RF01) | Passou |
| API-06 | POST /auth/signup | E-mail duplicado → 403 | Novo — RF01 | Passou |
| API-07 | POST /auth/signup + GET /users/me | Nome e sobrenome são salvos | Novo — RF01 | Falha esperada — BUG-002 |
| API-08 | POST /auth/signin | Credenciais válidas → 200 + token funcional | CT06 (RF02) | Passou |
| API-09 | POST /auth/signin | Senha incorreta → 403 | CT07 (RF02) | Passou |
| API-10 | POST /auth/signin | Usuário inexistente → 403 | CT08 (RF02) | Passou |
| API-11 | POST /auth/signin | Campos vazios → 400 | CT09 (RF02) | Passou |
| API-12 | GET /users/me | Não expõe o hash da senha | Novo — RF07 | Passou |
| API-13 | POST /movies | Filme válido → 201 e aparece na lista | CT14 (RF04) | Passou |
| API-14 | POST /movies | Título vazio → 400 e nada é criado | CT15 (RF04) | Passou |
| API-15 | POST /movies | Sem homepage/imgUrl (opcionais) → 201 | Novo — RF04 | Falha esperada — BUG-003 |
| API-16 | GET /movies/:id | Devolve os dados salvos | Novo — RF04 | Passou |
| API-17 | GET /movies/:id | Inexistente → 404 | Novo — RF04 | Falha esperada — BUG-004 |
| API-18 | GET /movies/:id | Id não numérico → 400 | Novo — RF04 | Passou |
| API-19 | GET /movies | Lista só os filmes do próprio usuário | Novo — RF07 | Passou |
| API-20 | PATCH /movies/:id | Dados válidos → 200 e persiste | CT16 (RF05) | Passou |
| API-21 | PATCH /movies/:id | Sem título → 400 e não altera | CT17 (RF05) | Passou |
| API-22 | PATCH /movies/:id | Filme de outro usuário → 403 | Novo — RF05/RF07 | Passou |
| API-23 | DELETE /movies/:id | Remove → 204 e some da lista | CT18 (RF06) | Passou |
| API-24 | DELETE /movies/:id | Filme de outro usuário → 403 e mantém | Novo — RF06/RF07 | Passou |
| API-25 | 6 rotas protegidas | Sem token → 401 (parametrizado, 6 execuções) | CT19 (RF07) | Passou |
| API-26 | GET /movies | Token inválido → 401 | Novo — RF07 | Passou |

## Testes de unidade (pytest) — `tests/unit/`

| Arquivo | Classe testada | Testes | Origem | Resultado |
|---|---|---|---|---|
| test_auth_service.py | AuthService | 7 | RF01, RF02 | Passou |
| test_movie_service.py | MovieService | 9 | RF04, RF05, RF06, RF07 | Passou |
| test_outros_modulos.py | JwtStrategy | 2 | RF07 | 1 passou, 1 falha esperada — BUG-006 |
| test_outros_modulos.py | UserService | 1 | RF07 | Passou |
| test_outros_modulos.py | AuthController | 2 | RF01, RF02 | Passou |
| test_outros_modulos.py | MovieController | 5 | RF04–RF06 | Passou |

## Cobertura dos casos manuais da Entrega 1

| Requisito | Casos manuais | Automatizado em |
|---|---|---|
| RF01 Cadastro | CT01–CT05 | UI-01…UI-05, API-01…API-07 |
| RF02 Login | CT06–CT09 | UI-06…UI-09, API-08…API-11 |
| RF03 Busca | CT10–CT13 | UI-15…UI-21 |
| RF04 Adicionar filme | CT14–CT15 | UI-10, UI-11, UI-19, API-13…API-18 |
| RF05 Editar filme | CT16–CT17 | UI-12, UI-13, API-20…API-22 |
| RF06 Remover filme | CT18 | UI-14, API-23, API-24 |
| RF07 Autenticação | CT19–CT20 | UI-22…UI-24, API-12, API-19, API-25, API-26 |

Os 20 casos manuais da Entrega 1 têm ao menos um teste automatizado (100%). A busca (RF03) não tem teste de API porque a chamada ao TMDB é feita direto pelo navegador, sem passar pelo backend.
