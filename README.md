# Movies DB — Testes Funcionais Automatizados

![Testes](https://github.com/ViniciusSouzaCosta/Topicos-Especiais-Entrega2/actions/workflows/testes.yml/badge.svg)

Entrega Única (2+3) da disciplina **Tópicos Especias para Computação 2 ** — UEA/EST, do curso de Sistemas de Informação.

O sistema sob teste é o mesmo da Entrega 1: uma aplicação full-stack de filmes favoritos ([projeto original](https://github.com/RaimondasSileikis/react-nestjs-movies-db), de Raimondas Sileikis) com frontend React (`movies-db/`), API NestJS + Prisma (`movies-db-server/`) e PostgreSQL. O código da aplicação não foi alterado; todo o trabalho desta entrega está nas pastas listadas abaixo.

| Pasta / arquivo | Conteúdo |
|---|---|
| `tests/ui/` | Suíte de interface — Playwright (TypeScript), 24 testes em 5 fluxos |
| `tests/api/` | Suíte de API — pytest + requests, 31 testes em 8 endpoints |
| `tests/unit/` | Testes de unidade — pytest, com cobertura medida pelo c8 (extra) |
| `docs/RASTREABILIDADE.md` | Tabela teste automatizado → caso manual (CT01–CT20) / requisito |
| `docs/RELATORIO_QUALIDADE.md` | Métricas, defeitos encontrados e análise crítica (extra) |
| `docs/TEST_PLAN.md` | Plano de testes e casos manuais da Entrega 1 |
| `evidencias/` | Relatórios gerados pelas ferramentas na execução |
| `.github/workflows/testes.yml` | Pipeline de CI (extra) |

## Resultado da última execução

| Suíte | Executados | Passaram | Falha esperada (defeito conhecido) |
|---|---|---|---|
| UI (Playwright) | 24 | 22 | 2 |
| API (pytest) | 31 | 27 | 4 |
| Unidade (pytest) | 26 | 25 | 1 |

**Falha esperada** significa que o teste está correto e o sistema está errado: o teste verifica o comportamento exigido e falha por causa de um defeito real do sistema (BUG-001 a BUG-006, descritos no relatório de qualidade). Esses testes são marcados com `xfail` (pytest) ou `test.fail` (Playwright), para que a suíte termine verde mostrando o defeito no relatório. Se o defeito for corrigido, o teste passa a acusar, avisando para retirar a marcação.

## Pré-requisitos

- **Node.js 18 ou 20** e npm (`node -v`)
- **Python 3.10+** (`python --version`)
- **Docker Desktop** em execução (para o PostgreSQL)
- Git

Os comandos abaixo funcionam no PowerShell (Windows) e no terminal do Linux/macOS. Todos partem da raiz do repositório.

## 1. Subir o sistema sob teste

**Banco de dados** (porta 5435, conforme `movies-db-server/docker-compose.yml`):

```bash
cd movies-db-server
docker compose up -d
```

**Backend** — crie o arquivo `movies-db-server/.env` com:

```
DATABASE_URL="postgresql://postgres:password123@localhost:5435/movies?schema=public"
JWT_SECRET="qualquer-segredo"
```

Depois, ainda em `movies-db-server`:

```bash
npm install
npx prisma migrate deploy
npm run start:dev
```

A API fica em http://localhost:3303. Deixe este terminal aberto.

**Frontend** — em um **segundo terminal**, a partir da raiz:

```bash
cd movies-db
npm install
npm start
```

A aplicação abre em http://localhost:3000. Deixe este terminal aberto também.

> Os testes **não precisam da chave do TMDB**: a suíte de UI substitui o TMDB por respostas fixas (mock). A chave `REACT_APP_DB_API_KEY` em `movies-db/.env` só é necessária para usar a busca manualmente.

## 2. Executar as suítes

Com backend e frontend no ar, abra um **terceiro terminal** na raiz do repositório.

### Testes de API (pytest)

```bash
cd tests/api
python -m pip install -r requirements.txt
python -m pytest
```

Relatórios gerados: `tests/api/reports/api-report.html` e `tests/api/reports/api-junit.xml`.

### Testes de interface (Playwright)

```bash
cd tests/ui
npm ci
npx playwright install chromium
npx playwright test
```

Relatórios gerados: `tests/ui/reports/html/index.html` (abra com `npx playwright show-report reports/html`) e `tests/ui/reports/ui-junit.xml`. Para ver o navegador durante os testes: `npx playwright test --headed`.

### Testes de unidade + cobertura (pytest) — não precisam do banco nem dos servidores

O backend é TypeScript, então o pytest não importa as classes diretamente: a suíte inicia um processo Node (`tests/unit/harness/bridge.js`) que carrega as classes reais compiladas, injeta os mocks que cada teste define e devolve o resultado e as chamadas feitas aos mocks. Por isso o backend precisa estar compilado antes:

```bash
cd movies-db-server
npm install
npx prisma generate
npm run build
```

Depois, a partir da raiz:

```bash
cd tests/unit
npm ci
python -m pip install -r requirements.txt
python -m pytest
```

Relatórios gerados: `tests/unit/reports/unit-report.html`, `tests/unit/reports/unit-junit.xml` e `tests/unit/reports/cobertura/index.html`. A cobertura é medida pelo c8 e mapeada de volta para os arquivos `.ts`; a execução falha se ela ficar abaixo de 70%.

### Configuração opcional

| Variável | Padrão | Uso |
|---|---|---|
| `API_URL` | `http://localhost:3303` | Endereço da API (pytest e helpers do Playwright) |
| `UI_URL` | `http://localhost:3000` | Endereço do frontend (Playwright) |
| `PW_CHANNEL` | — | `chrome` usa o Google Chrome instalado em vez do Chromium do Playwright |

## 3. Como os testes foram escritos

- **Independência:** cada teste cria o próprio usuário (e-mail único) e os próprios filmes pela API antes de começar. Nenhum teste depende de outro nem de dados pré-existentes, e a ordem de execução não importa (a suíte de UI roda em paralelo).
- **Sem esperas fixas:** nenhum `sleep`/`waitForTimeout`. O Playwright espera automaticamente pelos elementos e pelas asserções (`expect(...).toBeVisible()`, `toHaveURL`).
- **Seletores estáveis:** por papel acessível, placeholder e texto visível (`getByRole`, `getByPlaceholder`), não por posição ou classes geradas.
- **Asserções sobre o comportamento:** além do status HTTP, os testes de API verificam o corpo da resposta e o efeito persistido (ex.: depois do `DELETE`, o filme não aparece mais no `GET`). Os de UI verificam o que o usuário vê e o estado da sessão.
- **Cenários negativos:** 14 dos 24 testes de UI e 20 dos 31 de API exercitam entrada inválida, acesso indevido ou falha externa.

## Extras

| Item extra | Onde está | Evidência |
|---|---|---|
| **Testes de unidade** (+0,5) | `tests/unit/` — 26 testes em **pytest** cobrindo 6 classes: `AuthService`, `AuthController`, `JwtStrategy`, `MovieService`, `MovieController` e `UserService` | `evidencias/unidade/unit-report.html` e `unit-junit.xml` |
| **Cobertura de código** (+0,5) | c8 (cobertura nativa do V8, mapeada para os `.ts`), configurado em `tests/unit/conftest.py` com limite mínimo de 70% | `evidencias/unidade/cobertura/index.html` — 100% de linhas, ramos e funções nos módulos testados |
| **Mocks/stubs** (+0,25) | (1) API externa do TMDB substituída por respostas fixas com `page.route()` em `tests/ui/tests/04-busca-tmdb.spec.ts` (fixtures em `tests/ui/fixtures/`), incluindo simulação de falha 401 do TMDB; (2) banco (Prisma), `JwtService`, `ConfigService` e `argon2` substituídos por mocks/stubs nos testes de unidade (`tests/unit/harness/bridge.js`) | Testes UI-15 a UI-21 e todas as suítes de unidade |
| **Pipeline de CI/CD** (+0,75) | `.github/workflows/testes.yml` — a cada push e pull request roda a suíte de unidade e, com PostgreSQL como serviço, sobe backend e frontend e roda as suítes de API e UI; os relatórios ficam como artefatos da execução | Badge no topo deste README e aba *Actions* do repositório |
| **Relatório de qualidade** (+0,5) | `docs/RELATORIO_QUALIDADE.md` — métricas consolidadas, 6 defeitos com status e correção sugerida, análise crítica | — |

## Evidências de execução

A pasta `evidencias/` guarda os relatórios gerados pelas próprias ferramentas:

- `evidencias/api/api-report.html` e `api-junit.xml` — pytest
- `evidencias/ui/html/index.html` e `ui-junit.xml` — Playwright
- `evidencias/unidade/unit-report.html`, `unit-junit.xml` e `cobertura/index.html` — pytest + c8

As execuções do CI também ficam disponíveis na aba *Actions* (artefatos `relatorios-api-ui` e `relatorio-unidade-cobertura`).

## Créditos

Aplicação original: [Raimondas Sileikis](https://github.com/RaimondasSileikis/react-nestjs-movies-db). O README original, com detalhes da aplicação, está em `docs/README_APP_ORIGINAL.md`.

## Integrantes

-Vinícius Souza Costa 
/ Arthur Vinícius Menezes
/ José Victor de Matos
/ Felipe Alves Lopes
