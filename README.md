<p align="center">
  <img src="assets/demo.gif" alt="ARA 425 Tremor em ação: a agulha do sismógrafo desenha o traço do teste instável no papel quadriculado" width="820">
</p>

<p align="center">
  <img src="assets/logo.svg" alt="Logo do ARA 425 Tremor" width="140">
</p>

# ARA 425 Tremor

**O teste que treme, o papel denuncia**

Detector local de testes instáveis (*flaky*) a partir de históricos de
execuções que já estão na sua máquina. O Tremor lê registros em **JSON, CSV
ou JUnit XML**, mede para cada teste a taxa de falha, a alternância
passa/falha na sequência e **no mesmo commit**, e a instabilidade da
duração — e traduz tudo numa **magnitude na escala Richter de
instabilidade** (0 a 9), com classificação, sugestão de quarentena e a
evidência numérica que sustenta cada veredito.

Tudo roda **100% local**: Python 3 só com biblioteca padrão, servidor web
apenas em `127.0.0.1:4250`, nenhuma rede externa, nenhum histórico sai da
sua máquina.

![A estação sísmica do ARA 425 Tremor](assets/print.png)

## A estação

A interface é um sismógrafo de observatório antigo sobre a mesa de madeira:
tambor horizontal com **papel quadriculado**, braço com **agulha** que
desenha em SVG o traço do teste selecionado a partir dos dados reais (pico
vermelho = falha, amplitude proporcional à duração), **régua Richter** de
latão com ponteiro na magnitude e, ao lado, a **ficha de estação
datilografada** com os testes ordenados por magnitude, o carimbo de
quarentena e a evidência completa do teste clicado. Os comandos ficam numa
plaqueta de latão na base do aparelho: aponte um arquivo ou pasta local, ou
cole o histórico direto na ficha. Fontes do sistema, sem CDN.

## O que ele mede

Para cada teste, a partir das execuções válidas (puladas ficam fora das
taxas, mas são contadas):

| Medida | O que significa |
| --- | --- |
| Taxa de falha | falhas ÷ execuções válidas |
| Alternâncias | quantas vezes o resultado vira de passa para falha (ou o contrário) na sequência, e a taxa sobre as transições |
| Conflito no mesmo commit | commits em que o mesmo teste passou **e** falhou sem o código mudar — a assinatura clássica do flaky |
| Duração | média, desvio, mínimo, máximo e coeficiente de variação (desvio ÷ média) |
| Magnitude (0–9) | `9 × (0,40·alternância + 0,25·4p(1−p) + 0,20·conflito + 0,15·min(CV,1))` |

Classificação: **estável** (M < 1), **tremor leve** (M < 3), **tremor
moderado** (M < 5), **tremor forte** (M < 7), **tremor severo** (M ≥ 7),
**poucos registros** (menos de 3 execuções válidas) e **quebrado** (falha
em ≥ 90% das execuções — magnitude baixa de propósito: falhar sempre não é
tremor, é defeito). A sugestão é **quarentena recomendada** quando M ≥ 5 ou
há pelo menos 2 commits conflitantes com alternância ≥ 50%; **isolar em job
separado** quando M ≥ 3; **investigar** quando a falha é frequente ainda
que em blocos; e **manter na suíte** nos demais casos. Cada sugestão vem
acompanhada das evidências, nunca sozinha.

## Valores-âncora (exemplo embutido)

O exemplo determinístico embutido tem **102 registros, 6 testes, 35 falhas
(34,3%)**, 2 testes em tremor (M ≥ 3) e 1 em quarentena:

| Teste | Magnitude | Classe | Leitura |
| --- | ---: | --- | --- |
| `test_login_expira_sessao` | **8,33** | tremor severo | 10/20 falhas, 19/19 alternâncias, 10/10 commits conflitantes, CV 0,50 → quarentena |
| `test_pagamento_cartao` | **4,17** | tremor moderado | 5/20 falhas isoladas, 9 alternâncias → isolar e observar |
| `test_cache_expira` | **2,82** | tremor leve | 10/20 falhas em blocos, só 3 alternâncias → investigar |
| `test_upload_grande` | **0,86** | estável | nunca falha, mas CV de duração 0,64 |
| `test_busca_ordenacao` | **0,04** | estável | o controle da estação |
| `test_relatorio_mensal` | **0,00** | quebrado | 10/10 falhas: corrigir ou remover, não é flaky |

![Sismograma do exemplo embutido, gerado pelo código](assets/grafico.svg)

## Como rodar

Requer Python 3.10+ (testado em 3.12). Sem dependências para instalar.

```sh
./bin/ara425 demo                       # relatório do exemplo embutido
./bin/ara425 demo --json                # o mesmo, em JSON
./bin/ara425 scan historico.json        # um arquivo (JSON, CSV ou JUnit XML)
./bin/ara425 scan pasta-de-relatorios/  # uma pasta, recursivo
./bin/ara425 scan exemplos/historico.csv --json
./bin/ara425 serve                      # estação em http://127.0.0.1:4250
./bin/ara425 grafico                    # regrava assets/grafico.svg
./bin/ara425 help
```

Ou pelos atalhos do `Makefile`: `make demo`, `make scan PASTA=...`,
`make serve`, `make grafico`, `make testes`.

### Formatos aceitos

- **JSON** — lista de registros (ou objeto com `execucoes`/`runs`/`results`):
  `{"teste", "resultado", "duracao_s", "commit", "sequencia"}`. Aliases em
  inglês também valem (`test`, `status`, `duration`, `sha`, `run`) e
  resultados aceitam `passou/falhou/pulado`, `passed/failed/skipped`, `ok`,
  `error` etc. Veja [`exemplos/historico.json`](exemplos/historico.json).
- **CSV** — mesmas colunas com cabeçalho, vírgula ou ponto-e-vírgula,
  decimal com vírgula quando o delimitador é `;`.
  Veja [`exemplos/historico.csv`](exemplos/historico.csv).
- **JUnit XML simples** — `testsuite > testcase`, com `failure`/`error`
  como falha e `skipped` como pulado; o commit pode vir de
  `<property name="commit" value="..."/>` na suíte.
  Veja [`exemplos/junit.xml`](exemplos/junit.xml).

Numa pasta, os arquivos `.json`/`.csv`/`.xml` são lidos recursivamente em
ordem alfabética de caminho (a sequência global preserva essa ordem) e um
arquivo ilegível vira erro relatado no relatório, sem derrubar os demais.

### API local

Com `./bin/ara425 serve` no ar (só `127.0.0.1:4250`):

| Rota | Método | Resposta |
| --- | --- | --- |
| `/` | GET | a estação sísmica |
| `/api/saude` | GET | `{"ok": true, ...}` |
| `/api/exemplo` | GET | relatório do exemplo embutido |
| `/api/analisar` | POST | `{"caminho": "..."}` ou `{"conteudo": "...", "formato": "json\|csv\|xml"}` → relatório |

Erros em JSON com o código certo: **400** para corpo inválido ou histórico
ilegível/sem registros, **404** para rota ou caminho inexistente, **405**
para método errado numa rota conhecida.

## Privacidade

- O servidor escuta **somente em `127.0.0.1:4250`**; nada é exposto à rede.
- Nenhum dado é enviado para fora: sem telemetria, sem CDN, sem fontes ou
  scripts externos — a página é um único HTML com fontes do sistema.
- O Tremor só **lê** os arquivos que você apontar; não escreve no seu
  histórico, não roda os seus testes e não altera a sua suíte. Quarentena é
  uma sugestão com evidência, a decisão continua sua.

## Limitações

- A magnitude é uma heurística transparente (fórmula acima), não uma prova:
  poucos registros geram a classe “poucos registros” em vez de um veredito.
- Sem commit nos registros, o conflito no mesmo código não pode ser
  medido e esse termo da magnitude fica em zero.
- A ordem das execuções vem de `sequencia` (ou da ordem no arquivo/pasta);
  históricos fora de ordem distorcem a alternância.
- JUnit XML é o formato simples: sem `rerunFailure`/`flakyFailure` do
  Surefire, sem anexos, sem relatórios aninhados além de `testsuites`.
- Um teste renomeado aparece como dois testes; o Tremor não adivinha
  identidade entre nomes diferentes.
- Duração ausente não entra no coeficiente de variação.

## Estrutura

```
bin/ara425            lançador (demo/scan/serve/grafico/help)
src/tremor.py         parsers JSON/CSV/JUnit, métricas, magnitude, exemplo
src/web.py            estação sísmica (HTML/SVG) + API JSON local
src/grafico.py        sismograma SVG determinístico
src/cli.py            linha de comando
tests/test_tremor.py  núcleo, parsers, pasta, CLI, API e gráfico byte a byte
exemplos/             historico.json, historico.csv, junit.xml
tools/make_assets.py  gera print.png e demo.gif (820×460, PIL)
assets/               logo.svg, demo.gif, print.png, grafico.svg
```

## Testes

```sh
make testes
# ou: PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

26 testes cobrem os valores-âncora do exemplo, os três parsers (incluindo
aliases e decimal com vírgula), leitura de pasta com arquivo quebrado, a
CLI, a API (200/400/404/405) e o `grafico.svg` conferido byte a byte
contra o asset versionado. O CI (`.github/workflows/ci.yml`, Ubuntu 24.04,
Python 3.12) roda testes, demo e a conferência do gráfico a cada push.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
