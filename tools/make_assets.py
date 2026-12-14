#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) com PIL.

Desenha a estação do ARA 425 Tremor: parede do observatório, mesa e base
de madeira, tambor com papel quadriculado, régua Richter, agulha sobre o
traço real do teste mais instável do exemplo e a ficha datilografada.
O GIF revela o traço quadro a quadro, com a agulha acompanhando a tinta.
Uso: python3 tools/make_assets.py
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
from tremor import relatorio_demo  # noqa: E402

W, H = 820, 460
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def fonte(caminho, tamanho):
    return ImageFont.truetype(caminho, tamanho)


def pontos(teste, x0, x1, base, amp):
    serie = teste["serie"]
    passo = (x1 - x0) / max(len(serie), 1)
    dur_max = max((s["duracao_s"] or 0) for s in serie) or 1.0
    pts = []
    for i, item in enumerate(serie):
        x = x0 + passo * (i + 0.5)
        if item["resultado"] == "falhou":
            h = amp * (0.45 + 0.55 * (item["duracao_s"] or 0) / dur_max)
            pts += [(x - passo * 0.3, base), (x, base - h),
                    (x + passo * 0.3, base)]
        else:
            pts.append((x, base - amp * 0.07 * (item["duracao_s"] or 0)
                        / dur_max))
    return pts


def cena(rel, fracao=1.0):
    img = Image.new("RGB", (W, H), (46, 44, 40))
    d = ImageDraw.Draw(img, "RGBA")
    # parede e lambril
    for y in range(H):
        tom = 58 - y // 14
        d.line([(0, y), (W, y)], fill=(tom, tom - 2, tom - 7))
    d.rectangle([0, 392, W, H], fill=(30, 27, 22))
    # mesa de madeira
    d.rectangle([18, 356, 566, 442], fill=(74, 51, 30))
    for y in range(372, 442, 22):
        d.line([(18, y), (566, y)], fill=(52, 36, 18), width=2)
    # base do aparelho
    d.rounded_rectangle([34, 96, 550, 372], 6, fill=(94, 68, 38),
                        outline=(52, 36, 16), width=2)
    d.rounded_rectangle([34, 96, 550, 112], 6, fill=(122, 90, 48))
    for cx, cy in [(48, 110), (536, 110), (48, 358), (536, 358)]:
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(200, 167, 94),
                  outline=(80, 60, 24))
        d.line([(cx - 4, cy + 3), (cx + 4, cy - 3)], fill=(60, 44, 14),
               width=2)
    # placa gravada
    d.rounded_rectangle([142, 106, 442, 152], 4, fill=(200, 167, 94),
                        outline=(109, 85, 39), width=2)
    d.text((292, 118), "ARA 425 · TREMOR", font=fonte(SERIF, 19),
           fill=(44, 32, 8), anchor="ma")
    d.text((292, 137), "O teste que treme, o papel denuncia",
           font=fonte(SERIF, 11), fill=(70, 52, 16), anchor="ma")
    # régua Richter
    d.rounded_rectangle([52, 162, 92, 330], 3, fill=(184, 150, 84),
                        outline=(90, 68, 28), width=2)
    d.text((72, 166), "RICHTER", font=fonte(MONO_B, 8), fill=(44, 32, 8),
           anchor="ma")
    topo_r, base_r = 190, 318
    for m in range(10):
        y = base_r - (base_r - topo_r) * m / 9
        d.line([(58, y), (76, y)], fill=(44, 32, 8), width=2)
        d.text((80, y - 6), str(m), font=fonte(MONO, 10), fill=(44, 32, 8))
    teste = rel["testes"][0]
    y_mag = base_r - (base_r - topo_r) * teste["magnitude"] / 9
    d.polygon([(50, y_mag - 7), (50, y_mag + 7), (64, y_mag)],
              fill=(140, 47, 28))
    # tambor e papel quadriculado
    px0, py0, px1, py1 = 112, 162, 528, 330
    d.rectangle([px0, py0, px1, py1], fill=(243, 234, 210))
    for x in range(px0 + 16, px1, 16):
        d.line([(x, py0), (x, py1)], fill=(201, 185, 143), width=1)
    for y in range(py0 + 16, py1, 16):
        d.line([(px0, y), (px1, y)], fill=(201, 185, 143), width=1)
    for x in range(px0, px1 + 1, 80):
        d.line([(x, py0), (x, py1)], fill=(166, 143, 94), width=1)
    # sombra cilíndrica nas bordas do papel
    for i in range(26):
        alfa = int(90 * (1 - i / 26))
        d.line([(px0 + i, py0), (px0 + i, py1)], fill=(90, 64, 20, alfa))
        d.line([(px1 - i, py0), (px1 - i, py1)], fill=(90, 64, 20, alfa))
    d.rectangle([px0, py0, px1, py1], outline=(166, 143, 94), width=2)
    d.ellipse([px0 - 13, py0 - 6, px0 + 13, py1 + 6], fill=(110, 79, 44),
              outline=(52, 36, 16), width=2)
    d.ellipse([px1 - 13, py0 - 6, px1 + 13, py1 + 6], fill=(110, 79, 44),
              outline=(52, 36, 16), width=2)
    d.text((px0 + 14, py1 - 20), f"traço de {teste['teste']}",
           font=fonte(MONO, 11), fill=(87, 69, 42))
    # traço (revelado até `fracao`) e agulha
    base = 292
    for x in range(px0 + 8, px1 - 8, 10):
        d.line([(x, base), (x + 5, base)], fill=(166, 143, 94), width=1)
    pts = pontos(teste, px0 + 18, px1 - 34, base, 104)
    visiveis = max(2, int(len(pts) * fracao))
    trecho = pts[:visiveis]
    if len(trecho) > 1:
        d.line(trecho, fill=(38, 53, 94), width=3, joint="curve")
    for item, (x, y) in zip(
            [s for s in teste["serie"] if s["resultado"] == "falhou"],
            [p for p in pts if p[1] < base - 30]):
        if pts.index((x, y)) < visiveis:
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(163, 59, 38))
    ponta = trecho[-1]
    d.line([(px1 - 6, 178), ponta], fill=(42, 42, 42), width=4)
    d.ellipse([px1 - 17, 167, px1 + 5, 189], fill=(200, 167, 94),
              outline=(74, 58, 20), width=2)
    d.ellipse([ponta[0] - 5, ponta[1] - 5, ponta[0] + 5, ponta[1] + 5],
              fill=(163, 59, 38))
    d.text((52, 340), "tambor nº 425 · pico = falha",
           font=fonte(MONO, 11), fill=(227, 207, 150))
    d.text((532, 340), f"magnitude {teste['magnitude']:.2f} · "
           f"{teste['classe']}", font=fonte(MONO_B, 11),
           fill=(227, 207, 150), anchor="ra")
    # ficha de estação datilografada
    fx0, fy0, fx1, fy1 = 584, 66, 798, 430
    d.rectangle([fx0 + 6, fy0 + 8, fx1 + 6, fy1 + 8], fill=(0, 0, 0, 110))
    d.rectangle([fx0, fy0, fx1, fy1], fill=(248, 240, 218))
    for y in range(fy0 + 26, fy1 - 8, 22):
        d.line([(fx0 + 8, y), (fx1 - 8, y)], fill=(222, 206, 168), width=1)
    d.rectangle([fx0 + 62, fy0 - 10, fx0 + 152, fy0 + 10],
                fill=(216, 196, 140, 200))
    d.text(((fx0 + fx1) // 2, fy0 + 14), "FICHA DE ESTAÇÃO",
           font=fonte(MONO_B, 13), fill=(43, 33, 24), anchor="ma")
    d.line([(fx0 + 14, fy0 + 40), (fx1 - 14, fy0 + 40)],
           fill=(138, 109, 59), width=2)
    r = rel["resumo"]
    linhas = [f"registros {r['registros']} · testes {r['testes']}",
              f"falhas {r['falhas']} ({r['taxa_falha_geral']:.1%})",
              f"em tremor {r['em_tremor']}"]
    y = fy0 + 50
    for linha in linhas:
        d.text((fx0 + 16, y), linha, font=fonte(MONO, 11.5),
               fill=(77, 61, 36))
        y += 17
    y += 6
    # carimbo de quarentena
    d.rounded_rectangle([fx0 + 16, y, fx0 + 158, y + 26], 4,
                        outline=(140, 47, 28), width=3)
    d.text((fx0 + 87, y + 5), "QUARENTENA: 1", font=fonte(MONO_B, 12),
           fill=(140, 47, 28), anchor="ma")
    y += 36
    for t in rel["testes"]:
        cor = (140, 47, 28) if t["magnitude"] >= 5 else (43, 33, 24)
        nome = t["teste"].replace("test_", "")
        d.text((fx0 + 16, y), f"M {t['magnitude']:.2f}", font=fonte(MONO_B, 11),
               fill=cor)
        d.text((fx0 + 74, y), nome[:18], font=fonte(MONO, 11),
               fill=(43, 33, 24))
        y += 15
        d.text((fx0 + 74, y), t["classe"], font=fonte(MONO, 10),
               fill=(109, 85, 39))
        y += 19
    return img


def main():
    rel = relatorio_demo()
    assets = RAIZ / "assets"
    assets.mkdir(exist_ok=True)
    cena(rel, 1.0).save(assets / "print.png")
    quadros = [cena(rel, (i + 1) / 26) for i in range(26)]
    quadros += [cena(rel, 1.0)] * 8
    quadros[0].save(assets / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=110, loop=0)
    print(f"print.png e demo.gif gravados em {assets} ({W}x{H})")


if __name__ == "__main__":
    main()
