# Relatório de qualidade — Movies DB (React + NestJS)

Sistema sob teste: fork de [RaimondasSileikis/react-nestjs-movies-db](https://github.com/RaimondasSileikis/react-nestjs-movies-db), mesmo sistema da Entrega 1.
Data da execução consolidada: 07/12/2026. Relatórios brutos em `evidencias/`.

## 1. Métricas consolidadas

| Suíte | Ferramenta | Testes executados | Passaram | Falhas esperadas (defeito conhecido) | Falhas inesperadas |
|---|---|---|---|---|---|
| UI | Playwright 1.49 (Chromium) | 24 | 22 | 2 | 0 |
| API | pytest 8 + requests | 31 | 27 | 4 | 0 |
| Unidade | pytest 8 + c8 | 26 | 25 | 1 | 0 |
| **Total** | | **81** | **74** | **7** | **0** |

| Indicador | Valor |
|---|---|
| Casos manuais da Entrega 1 automatizados | 20 de 20 (100%) |
| Requisitos com teste automatizado | 7 de 7 (RF01–RF07) |
| Fluxos críticos de UI cobertos | 5 (cadastro, login, gerenciamento de filmes, busca TMDB, sessão/logout) |
| Endpoints de API cobertos | 8 (`POST /auth/signup`, `POST /auth/signin`, `GET /users/me`, `GET /movies`, `GET /movies/:id`, `POST /movies`, `PATCH /movies/:id`, `DELETE /movies/:id`) |
| Cenários negativos (entrada inválida, acesso indevido ou falha externa) | UI: 14 de 24 · API: 20 de 31 |
| Cobertura de código (módulos testados) | 100% de linhas, ramos e funções (limite mínimo configurado: 70%) |
| Defeitos encontrados | 6 (1 na Entrega 1, 5 novos nesta entrega) |
| Tempo de execução | UI ≈ 42 s · API ≈ 3 s · Unidade ≈ 1 s |

## 2. Defeitos encontrados

Nenhum defeito foi corrigido: o código da aplicação é de terceiros e foi mantido como está, para que os testes mostrem o comportamento real. Cada defeito tem um teste que falha enquanto ele existir; os testes estão marcados como falha esperada para a suíte continuar verde, e passam a acusar (XPASS) assim que o defeito for corrigido.

| ID | Defeito | Severidade | Status | Detectado por | Correção sugerida |
|---|---|---|---|---|---|
| BUG-001 | Cadastro aceita senha com menos de 6 caracteres (regra de negócio da seção 5.2 do plano) | Alta | Aberto | CT03 manual (Entrega 1), UI-03, API-03 | `@MinLength(6)` no `password` de `auth/dto/auth.dto.ts` e `minLength={6}` no campo do `SignUp.tsx` |
| BUG-002 | Nome e sobrenome do formulário de cadastro são descartados; o usuário fica com `firstName`/`lastName` nulos | Média | Aberto | API-07 | Incluir os campos no `AuthDto` (o `whitelist: true` remove o que não está no DTO) e gravá-los em `AuthService.signup` |
| BUG-003 | `POST /movies` sem `homepage` ou `imgUrl` retorna 500: o DTO declara os campos como opcionais, mas no banco são `NOT NULL` | Média | Aberto | API-15 | Tornar as colunas opcionais no `schema.prisma` (nova migração) ou obrigatórias no DTO |
| BUG-004 | `GET /movies/:id` de filme inexistente ou de outro usuário retorna 200 com corpo vazio em vez de 404 | Baixa | Aberto | API-17 | Lançar `NotFoundException` em `MovieService.getMovieById` quando o resultado for nulo |
| BUG-005 | Ao adicionar um filme do TMDB aos favoritos, o gênero não é repassado: `validGenre` recebe `true`/`''` (resultado do `includes`) em vez do nome do gênero, e o campo cai em "action" para qualquer filme | Média | Aberto | UI-20 | Em `DbMovieCard.tsx`, usar o próprio gênero em minúsculas quando ele estiver na lista válida |
| BUG-006 | Token JWT válido de um usuário que não existe mais causa `TypeError` (500) em `JwtStrategy.validate` em vez de 401 | Baixa (latente: não há rota para excluir usuário) | Aberto | Teste de unidade `test_jwt_strategy_token_de_usuario_removido_resulta_em_401` | Lançar `UnauthorizedException` quando `findUnique` devolver `null` |

### BUG-005 em detalhe (encontrado pela automação de UI)

**Passos:** logar → TMDB → abrir um filme de comédia (ex.: *The Mask*, gênero "Comedy") → "Add this movie to favorite".
**Esperado:** o campo de gênero vem com "Comedy". **Obtido:** o campo vem com "Action".
O defeito passou despercebido na Entrega 1 porque o caso manual usou "Batman", que é de ação: o valor errado coincidia com o certo. Só apareceu quando o teste automatizado usou um filme de outro gênero no mock do TMDB.

## 3. Análise crítica

**O que funcionou bem.** As regras de autorização estão consistentes: nenhum teste conseguiu ler, editar ou remover filme de outro usuário, e todas as rotas protegidas respondem 401 sem token. A validação de entrada via DTO + `ValidationPipe` cobre bem campos vazios e e-mail inválido, e o frontend repassa as mensagens do backend ao usuário.

**Onde está o risco.** Quatro dos seis defeitos têm a mesma raiz: divergência entre camadas que deveriam concordar — DTO × banco (BUG-003), formulário × DTO (BUG-002), regra de negócio × DTO (BUG-001) e componente × formulário (BUG-005). O sistema não tem nenhum teste próprio (o único arquivo era o e2e de exemplo do Nest, que testa uma rota inexistente), então nada impedia essas divergências.

**Limitações desta avaliação.**
- O TMDB foi substituído por respostas fixas (mock com `page.route`). Isso deixa os testes estáveis e sem chave de API, mas não verifica o contrato real do TMDB; uma mudança no formato da resposta deles não seria percebida. A busca real foi verificada manualmente na Entrega 1 (CT10–CT13).
- A cobertura de 100% vale para os seis módulos com lógica (serviços, controllers e estratégia JWT). Módulos de configuração do Nest (`*.module.ts`, `main.ts`) e o frontend não têm testes de unidade; o frontend é coberto só pela suíte de UI.
- Cobertura alta não significa ausência de defeitos: o BUG-002 e o BUG-003 estão em código 100% coberto pelos testes de unidade e só aparecem com o banco real, por isso as três camadas de teste se complementam.

**Recomendação.** Corrigir primeiro o BUG-001 (segurança) e o BUG-003 (erro 500 exposto pela API). Depois, remover as marcações de falha esperada dos testes correspondentes, que passam a servir como testes de regressão.
