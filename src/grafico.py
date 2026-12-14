"""Gráfico SVG do ARA 425 Tremor: a folha do sismógrafo, gerada pelo código.

Determinístico byte a byte a partir do exemplo embutido: papel quadriculado,
um traço de caneta por teste (pico = falha, amplitude pela duração) e a
escala Richter de instabilidade à direita. Sem fontes externas.
"""

from __future__ import annotations

import html

from tremor import NOME, SLOGAN, relatorio_demo

LARGURA, ALTURA = 980, 560
PAPEL = "#f3ead2"
GRADE = "#c9b98f"
GRADE_FORTE = "#a68f5e"
TINTA = "#2e2a24"
CANETA = "#26355e"
FALHA = "#a33b26"


def _traco(teste: dict, x0: float, x1: float, y_base: float,
           amplitude: float) -> str:
    serie = teste["serie"]
    if not serie:
        return ""
    passo = (x1 - x0) / max(len(serie), 1)
    dur_max = max((s["duracao_s"] or 0) for s in serie) or 1.0
    pontos, marcas = [], []
    for i, item in enumerate(serie):
        x = x0 + passo * (i + 0.5)
        if item["resultado"] == "falhou":
            altura = amplitude * (0.45 + 0.55 * (item["duracao_s"] or 0) / dur_max)
            pontos += [(x - passo * 0.28, y_base), (x, y_base - altura),
                       (x + passo * 0.28, y_base)]
            marcas.append(
                f'<circle cx="{x:.1f}" cy="{y_base - altura:.1f}" r="2.6" '
                f'fill="{FALHA}"/>')
        elif item["resultado"] == "pulado":
            pontos.append((x, y_base))
            marcas.append(
                f'<circle cx="{x:.1f}" cy="{y_base:.1f}" r="2.2" '
                f'fill="none" stroke="{GRADE_FORTE}"/>')
        else:
            # passa: a caneta quase não sai da linha, só respira com a duração
            pontos.append((x, y_base - amplitude * 0.08
                           * (item["duracao_s"] or 0) / dur_max))
    caminho = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pontos)
    return (f'<path d="{caminho}" fill="none" stroke="{CANETA}" '
            f'stroke-width="1.7" stroke-linejoin="round"/>'
            + "".join(marcas))


def gerar_svg(rel: dict | None = None) -> str:
    rel = rel or relatorio_demo()
    testes = rel["testes"]
    x0, x1 = 238, 792
    topo, faixa = 118, 62
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGURA}" '
        f'height="{ALTURA}" viewBox="0 0 {LARGURA} {ALTURA}" '
        f'font-family="Courier New, monospace">',
        f'<rect width="{LARGURA}" height="{ALTURA}" fill="{PAPEL}"/>',
    ]
    # papel quadriculado do tambor
    for x in range(24, LARGURA - 23, 18):
        forte = (x - 24) % 90 == 0
        partes.append(
            f'<line x1="{x}" y1="86" x2="{x}" y2="{ALTURA - 44}" '
            f'stroke="{GRADE_FORTE if forte else GRADE}" '
            f'stroke-width="{0.9 if forte else 0.45}" opacity="0.65"/>')
    for y in range(86, ALTURA - 43, 18):
        forte = (y - 86) % 90 == 0
        partes.append(
            f'<line x1="24" y1="{y}" x2="{LARGURA - 24}" y2="{y}" '
            f'stroke="{GRADE_FORTE if forte else GRADE}" '
            f'stroke-width="{0.9 if forte else 0.45}" opacity="0.65"/>')
    partes += [
        f'<rect x="24" y="86" width="{LARGURA - 48}" height="{ALTURA - 130}" '
        f'fill="none" stroke="{GRADE_FORTE}" stroke-width="1.6"/>',
        f'<text x="34" y="44" font-size="25" letter-spacing="3" '
        f'fill="{TINTA}">{html.escape(NOME.upper())}</text>',
        f'<text x="36" y="68" font-size="14" fill="{TINTA}">'
        f'{html.escape(SLOGAN)} · exemplo embutido, '
        f'{rel["resumo"]["registros"]} registros</text>',
        f'<text x="{x0}" y="106" font-size="11" fill="{TINTA}">'
        f'sequência de execuções →   pico vermelho = falha · '
        f'amplitude ∝ duração</text>',
    ]
    for i, teste in enumerate(testes):
        y_base = topo + i * faixa + 34
        partes.append(
            f'<line x1="{x0}" y1="{y_base}" x2="{x1}" y2="{y_base}" '
            f'stroke="{GRADE_FORTE}" stroke-width="0.8" '
            f'stroke-dasharray="3 4"/>')
        partes.append(
            f'<text x="{x0 - 12}" y="{y_base - 8}" font-size="12.5" '
            f'text-anchor="end" fill="{TINTA}">'
            f'{html.escape(teste["teste"])}</text>')
        partes.append(
            f'<text x="{x0 - 12}" y="{y_base + 9}" font-size="11" '
            f'text-anchor="end" fill="{FALHA if teste["magnitude"] >= 5 else TINTA}">'
            f'M {teste["magnitude"]:.2f} · {html.escape(teste["classe"])}</text>')
        partes.append(_traco(teste, x0, x1, y_base, 30))
    # escala Richter de instabilidade: régua vertical à direita
    rx, ry0, ry1 = 852, 118, 118 + 5 * faixa + 34
    partes.append(
        f'<text x="{rx}" y="106" font-size="11" text-anchor="middle" '
        f'fill="{TINTA}">RICHTER</text>')
    partes.append(
        f'<line x1="{rx}" y1="{ry0}" x2="{rx}" y2="{ry1}" '
        f'stroke="{TINTA}" stroke-width="2"/>')
    for m in range(10):
        y = ry1 - (ry1 - ry0) * m / 9
        partes.append(
            f'<line x1="{rx - 9}" y1="{y:.1f}" x2="{rx + 9}" y2="{y:.1f}" '
            f'stroke="{TINTA}" stroke-width="1.4"/>'
            f'<text x="{rx + 16}" y="{y + 4:.1f}" font-size="11" '
            f'fill="{TINTA}">{m}</text>')
    for teste in testes:
        y = ry1 - (ry1 - ry0) * teste["magnitude"] / 9
        partes.append(
            f'<path d="M {rx - 26} {y:.1f} l 12 -5 l 0 10 z" '
            f'fill="{FALHA if teste["magnitude"] >= 5 else CANETA}"/>')
    partes.append(
        f'<text x="34" y="{ALTURA - 18}" font-size="11.5" fill="{TINTA}">'
        f'quarentena: '
        f'{html.escape(", ".join(rel["resumo"]["quarentena"]) or "nenhum teste")}'
        f' · gerado por ./bin/ara425 grafico</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
