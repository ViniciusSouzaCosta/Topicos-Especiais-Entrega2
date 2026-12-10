"""Infraestrutura da suíte de unidade em pytest.

O backend é TypeScript, então o pytest não importa as classes diretamente:
ele inicia uma vez por sessão o processo `harness/bridge.js`, que carrega as
classes reais compiladas em `movies-db-server/dist/`, injeta mocks no construtor
conforme cada teste pede e devolve o resultado e as chamadas feitas aos mocks.

O processo roda sob o c8, que mede a cobertura e a mapeia de volta para os
arquivos .ts (relatório em reports/cobertura/). A sessão falha se a cobertura
dos módulos testados ficar abaixo de 70%.
"""
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
BACKEND = (HERE / "../../movies-db-server").resolve()
DIST = BACKEND / "dist"
C8 = HERE / "node_modules" / "c8" / "bin" / "c8.js"
REPORTS = HERE / "reports"

# Módulos com lógica de negócio sob teste (o restante é configuração do Nest)
MODULES = [
    "auth/auth.service",
    "auth/auth.controller",
    "auth/strategy/jwt.strategy",
    "movie/movie.service",
    "movie/movie.controller",
    "user/user.service",
]
MIN_COVERAGE = 70

_coverage = {"output": "", "returncode": None}


@dataclass
class Outcome:
    ok: bool
    result: object = None
    error: dict = field(default_factory=dict)
    calls: list = field(default_factory=list)

    def calls_to(self, path):
        """Lista com os argumentos de cada chamada feita ao mock `path`."""
        return [c["args"] for c in self.calls if c["path"] == path]


class Bridge:
    def __init__(self, proc):
        self.proc = proc

    def call(self, target, method, args=(), deps=(), mocks=None) -> Outcome:
        request = {"target": target, "method": method, "args": list(args), "deps": list(deps), "mocks": mocks or {}}
        self.proc.stdin.write(json.dumps(request) + "\n")
        self.proc.stdin.flush()
        response = json.loads(self.proc.stdout.readline())
        if not response["ok"] and response["error"].get("name") == "BridgeError":
            pytest.fail(f"Falha na ponte Node: {response['error']['message']}")
        return Outcome(response["ok"], response.get("result"), response.get("error") or {}, response["calls"])


@pytest.fixture(scope="session")
def unit():
    if not (DIST / "main.js").exists():
        pytest.exit("Backend não compilado. Rode em movies-db-server: npx prisma generate && npm run build", returncode=2)
    if not C8.exists():
        pytest.exit("Dependência ausente. Rode em tests/unit: npm ci", returncode=2)

    REPORTS.mkdir(exist_ok=True)
    cmd = [
        "node", str(C8),
        "--reporter=html", "--reporter=text", "--reporter=json-summary",
        f"--report-dir={REPORTS / 'cobertura'}",
        "--check-coverage", f"--lines={MIN_COVERAGE}", f"--functions={MIN_COVERAGE}", f"--branches={MIN_COVERAGE}",
        *[f"--include=dist/{m}.js" for m in MODULES],
        "node", str(HERE / "harness" / "bridge.js"),
    ]
    proc = subprocess.Popen(
        cmd, cwd=BACKEND, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8",
    )
    handshake = proc.stdout.readline()
    if '"ready":true' not in handshake:
        proc.kill()
        pytest.exit(f"A ponte Node não iniciou: {handshake}{proc.stdout.read()}", returncode=2)

    yield Bridge(proc)

    # encerrar a ponte faz o c8 gerar o relatório de cobertura
    proc.stdin.close()
    _coverage["output"] = proc.stdout.read()
    _coverage["returncode"] = proc.wait(timeout=60)


def pytest_terminal_summary(terminalreporter):
    if _coverage["returncode"] is None:
        return
    terminalreporter.section("cobertura de código (c8, arquivos TypeScript)")
    terminalreporter.write(_coverage["output"])
    if _coverage["returncode"] != 0:
        terminalreporter.write_line(f"Cobertura abaixo do mínimo de {MIN_COVERAGE}%.", red=True)
    else:
        terminalreporter.write_line(f"Relatório HTML: {REPORTS / 'cobertura' / 'index.html'}")


def pytest_sessionfinish(session):
    if _coverage["returncode"] not in (None, 0):
        session.exitstatus = 1
