"""CLI do ARA 425 Tremor: demo / scan / serve / grafico / help."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from tremor import HOST, NOME, PORTA, SLOGAN, escanear, relatorio_demo, \
    texto_relatorio

AJUDA = f"""{NOME} — {SLOGAN}

Detector local de testes instáveis (flaky) a partir de históricos de
execuções em JSON, CSV ou JUnit XML. Nada sai da sua máquina.

Uso:
  ./bin/ara425 demo              relatório do exemplo embutido
  ./bin/ara425 demo --json       o mesmo, em JSON
  ./bin/ara425 scan <caminho>    analisa um arquivo ou uma pasta
  ./bin/ara425 scan <caminho> --json
  ./bin/ara425 serve             estação web em http://{HOST}:{PORTA}
  ./bin/ara425 grafico [destino] grava o sismograma SVG
                                 (padrão: assets/grafico.svg)
  ./bin/ara425 help              esta ajuda

Formatos aceitos:
  JSON  lista de {{"teste", "resultado", "duracao_s", "commit", "sequencia"}}
        (aliases em inglês também: test/status/duration/sha/run)
  CSV   mesmas colunas, com cabeçalho; vírgula ou ponto-e-vírgula
  XML   JUnit simples: testsuite > testcase, failure/error/skipped;
        commit via <property name="commit" value="..."/>
"""


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    comando = args[0] if args else "help"
    resto = args[1:]

    if comando in ("help", "--help", "-h", "ajuda"):
        print(AJUDA)
        return 0

    if comando == "demo":
        rel = relatorio_demo()
        print(json.dumps(rel, ensure_ascii=False, indent=2)
              if "--json" in resto else texto_relatorio(rel), end="")
        return 0

    if comando == "scan":
        caminhos = [a for a in resto if not a.startswith("--")]
        if len(caminhos) != 1:
            print("uso: ./bin/ara425 scan <arquivo-ou-pasta> [--json]",
                  file=sys.stderr)
            return 2
        try:
            rel = escanear(caminhos[0])
        except FileNotFoundError as exc:
            print(f"erro: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(rel, ensure_ascii=False, indent=2)
              if "--json" in resto else texto_relatorio(rel), end="")
        return 0

    if comando == "grafico":
        from grafico import gerar_svg
        destino = Path(resto[0]) if resto else \
            Path(__file__).resolve().parent.parent / "assets" / "grafico.svg"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(gerar_svg(), encoding="utf-8")
        print(f"sismograma gravado em {destino}")
        return 0

    if comando == "serve":
        from web import servir
        servir()
        return 0

    print(f"comando desconhecido: {comando}\n", file=sys.stderr)
    print(AJUDA, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
