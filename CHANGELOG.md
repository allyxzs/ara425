# Changelog — ARA 425 Tremor

## 1.0.0 — 2026-12-14

Primeira versão da estação sísmica de testes instáveis.

- Detector local de testes *flaky* a partir de históricos em JSON, CSV e
  JUnit XML simples (arquivo único ou pasta recursiva, com erros relatados
  por arquivo sem derrubar a leitura).
- Por teste: taxa de falha, alternância passa/falha na sequência, conflito
  passa/falha no mesmo commit, duração média/desvio/coeficiente de variação.
- Escala Richter de instabilidade (magnitude 0–9) com fórmula transparente,
  classificação (estável, tremor leve/moderado/forte/severo, poucos
  registros, quebrado) e sugestão de quarentena sempre com evidência.
- Exemplo embutido determinístico: 102 registros, 6 testes, magnitude
  máxima 8,33 (`test_login_expira_sessao`, quarentena recomendada).
- CLI `bin/ara425` com `demo`, `scan <arquivo-ou-pasta>`, `serve`,
  `grafico` e `help` (relatório em texto ou `--json`).
- Estação web em `127.0.0.1:4250`: sismógrafo com tambor de papel
  quadriculado, agulha que desenha o traço do teste em SVG a partir dos
  dados, régua Richter de latão e ficha de estação datilografada.
  API JSON com 200/400/404/405.
- `assets/grafico.svg` gerado pelo código e conferido byte a byte nos
  testes e no CI; `print.png`/`demo.gif` 820×460 via `tools/make_assets.py`.
- 26 testes `unittest` (núcleo, parsers, pasta, CLI, API, gráfico).
