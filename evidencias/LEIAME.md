# Evidências de execução

Relatórios gerados pelas próprias ferramentas na execução de 07/12/2026 (Linux, Google Chrome, Node 22, Python 3.13), com banco recriado do zero antes da execução.

| Suíte | Relatório da ferramenta | Log do terminal | Captura |
|---|---|---|---|
| UI (Playwright) | `ui/html/index.html`, `ui/ui-junit.xml` | `ui/execucao-ui.log` | `captura-ui-playwright.png` |
| API (pytest) | `api/api-report.html`, `api/api-junit.xml` | `api/execucao-api.log` | `captura-api-pytest.png` |
| Unidade + cobertura (pytest + c8) | `unidade/unit-report.html`, `unidade/unit-junit.xml`, `unidade/cobertura/index.html` | `unidade/execucao-unidade.log` | `captura-unidade-cobertura.png` |

Como ler os resultados:

- **Playwright:** testes com as etiquetas `falha-esperada` e `BUG-00X` aparecem com ✓ porque falharam como esperado (o defeito existe). No log do terminal eles aparecem com ✘ e a contagem final é "24 passed".
- **pytest:** a linha de resumo mostra `27 passed, 4 xfailed`. "Expected failures" são os testes ligados aos BUG-001 a BUG-004.
- **pytest (unidade):** a linha de resumo mostra `25 passed, 1 xfailed`; o xfail é o teste do BUG-006. A tabela de cobertura do c8 aparece no fim do log.

As execuções do GitHub Actions (aba *Actions*) geram os mesmos relatórios como artefatos.
