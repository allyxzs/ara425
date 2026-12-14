"""Estação web local do ARA 425 Tremor — só 127.0.0.1, sem rede externa.

Objeto único: um sismógrafo de observatório antigo sobre a mesa — tambor
horizontal com papel quadriculado onde a agulha desenha, em SVG e a partir
dos dados reais, o traço do teste selecionado (pico = falha), régua Richter
de instabilidade em latão e, ao lado, a ficha de estação datilografada com
os testes, as evidências e o carimbo de quarentena. API JSON 200/400/404/405.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from tremor import HOST, NOME, PORTA, SLOGAN, analisar, escanear, \
    ler_texto, relatorio_demo

PAGINA = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 425 Tremor — estação sísmica de testes instáveis</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; min-height: 100vh; padding: 26px 16px 34px; color: #e8ddc4;
    font-family: Georgia, "Times New Roman", serif;
    /* parede do observatório: reboco escuro, lambril embaixo, vinheta */
    background:
      radial-gradient(ellipse 95% 70% at 50% 30%, transparent 52%, rgba(0,0,0,.66) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,.022) 0 2px, transparent 2px 7px),
      linear-gradient(180deg, #3a3833 0%, #2e2c28 62%, #23211d 62.2%, #1b1915 100%);
  }
  .sala { max-width: 1180px; margin: 0 auto; display: grid;
    grid-template-columns: minmax(0, 1.62fr) minmax(300px, 1fr);
    gap: 26px; align-items: start; }
  @media (max-width: 900px) { .sala { grid-template-columns: 1fr; } }

  /* ============ a mesa e a base de madeira do aparelho ============ */
  .mesa { padding: 30px 26px 22px; border-radius: 6px;
    background:
      repeating-linear-gradient(0deg, rgba(0,0,0,.28) 0 2px, transparent 2px 118px),
      repeating-linear-gradient(93deg, rgba(120,72,30,.16) 0 3px, transparent 3px 11px),
      linear-gradient(178deg, #5d4126, #4a331e 55%, #38260f);
    box-shadow: 0 30px 60px rgba(0,0,0,.65), inset 0 2px 0 rgba(255,220,170,.22); }
  .base { position: relative; padding: 20px 20px 16px; border-radius: 5px;
    background: linear-gradient(180deg, #6e4f2c, #553b1f 70%, #43301a);
    box-shadow: inset 0 2px 0 rgba(255,224,175,.35),
      inset 0 -8px 18px rgba(0,0,0,.5), 0 14px 30px rgba(0,0,0,.55); }
  .parafuso { position: absolute; width: 13px; height: 13px; border-radius: 50%;
    background: radial-gradient(circle at 35% 30%, #e8d9a8, #a8894e 55%, #5f4a22);
    box-shadow: inset 0 -2px 3px rgba(0,0,0,.6); }
  .parafuso::after { content: ""; position: absolute; left: 1px; right: 1px;
    top: 5.5px; height: 2px; background: rgba(40,28,8,.75); transform: rotate(38deg); }

  /* placa gravada do fabricante */
  .placa { margin: 0 auto 16px; width: fit-content; max-width: 100%;
    text-align: center; padding: 8px 26px 9px; border-radius: 3px; color: #2c2008;
    background: linear-gradient(180deg, #d9bd7d, #b3924f 55%, #96793c);
    box-shadow: inset 0 1px 0 rgba(255,246,210,.8), inset 0 -2px 4px rgba(70,50,10,.55),
      0 3px 8px rgba(0,0,0,.45); }
  .placa h1 { margin: 0; font-size: 21px; letter-spacing: 5px; font-weight: normal; }
  .placa p { margin: 2px 0 0; font-style: italic; font-size: 13.5px; letter-spacing: .4px; }

  /* ============ tambor, papel e agulha ============ */
  .aparelho { display: flex; gap: 14px; align-items: stretch; }
  .regua { flex: 0 0 52px; position: relative; border-radius: 3px; color: #2c2008;
    background: linear-gradient(90deg, #8a6d35, #c8a75e 30%, #a8894e 70%, #77602e);
    box-shadow: inset 0 0 0 1px rgba(60,42,8,.6), 0 4px 10px rgba(0,0,0,.4);
    font-family: "Courier New", monospace; }
  .regua .titulo { position: absolute; top: 6px; left: 0; right: 0;
    text-align: center; font-size: 9.5px; letter-spacing: 1.5px; }
  .regua .marca { position: absolute; left: 8px; right: 22px; height: 1.6px;
    background: rgba(44,32,8,.8); }
  .regua .marca b { position: absolute; right: -19px; top: -6px; font-size: 11px; }
  .regua .ponteiro { position: absolute; left: 2px; width: 0; height: 0;
    border-top: 7px solid transparent; border-bottom: 7px solid transparent;
    border-left: 13px solid #8c2f1c; filter: drop-shadow(0 1px 1px rgba(0,0,0,.5));
    transition: top .8s cubic-bezier(.3,1.4,.4,1); }

  .tambor { flex: 1; min-width: 0; position: relative; }
  .papel { position: relative; height: 330px; border-radius: 4px; overflow: hidden;
    /* papel quadriculado enrolado: sombra cilíndrica nas bordas */
    background:
      linear-gradient(90deg, rgba(90,64,20,.42), transparent 9%, transparent 91%, rgba(90,64,20,.42)),
      linear-gradient(180deg, rgba(90,64,20,.20), transparent 12%, transparent 88%, rgba(90,64,20,.26)),
      repeating-linear-gradient(0deg, rgba(166,143,94,.34) 0 1px, transparent 1px 18px),
      repeating-linear-gradient(90deg, rgba(166,143,94,.34) 0 1px, transparent 1px 18px),
      repeating-linear-gradient(0deg, rgba(166,143,94,.55) 0 1px, transparent 1px 90px),
      repeating-linear-gradient(90deg, rgba(166,143,94,.55) 0 1px, transparent 1px 90px),
      linear-gradient(175deg, #f6edd4, #efe2c2 70%, #e7d6ae);
    box-shadow: inset 0 0 46px rgba(110,80,30,.35), 0 10px 26px rgba(0,0,0,.5); }
  .papel svg { position: absolute; inset: 0; width: 100%; height: 100%; }
  .disco { position: absolute; top: 50%; width: 26px; height: 356px;
    transform: translateY(-50%); border-radius: 50%; z-index: 2;
    background: radial-gradient(ellipse at 50% 50%, #c8a75e 0 12%, #6e4f2c 13% 55%, #4a331e 78%, #2e1f0e);
    box-shadow: 0 8px 18px rgba(0,0,0,.55), inset 0 0 0 2px rgba(30,20,6,.5); }
  .disco.esq { left: -13px; } .disco.dir { right: -13px; }
  .eixo { position: absolute; left: -30px; right: -30px; top: 50%; height: 7px;
    transform: translateY(-50%); z-index: 1; border-radius: 4px;
    background: linear-gradient(180deg, #d9bd7d, #77602e); }
  .legenda-papel { position: absolute; left: 16px; top: 10px; z-index: 3;
    font-family: "Courier New", monospace; font-size: 12px; color: #57452a; }
  .legenda-papel b { color: #33270f; }

  /* manivela e torre do braço */
  .rodape-aparelho { display: flex; justify-content: space-between;
    align-items: center; margin-top: 14px; gap: 12px; flex-wrap: wrap;
    font-family: "Courier New", monospace; font-size: 12px; color: #e3cf96; }
  .manivela { width: 44px; height: 44px; border-radius: 50%; position: relative;
    border: 5px solid #2c2c2c; background: radial-gradient(circle, #8a6d35 0 22%, transparent 23%);
    box-shadow: 0 4px 10px rgba(0,0,0,.5); animation: gira 14s linear infinite; }
  .manivela::before, .manivela::after { content: ""; position: absolute;
    background: #2c2c2c; left: 50%; top: 2px; width: 5px; height: 34px;
    transform: translateX(-50%); }
  .manivela::after { transform: translateX(-50%) rotate(90deg); }
  @keyframes gira { to { transform: rotate(360deg); } }
  @media (prefers-reduced-motion: reduce) { .manivela { animation: none; } }

  /* comandos: plaqueta de latão com campo e chaves */
  .comandos { margin-top: 16px; padding: 13px 15px; border-radius: 4px;
    background: linear-gradient(180deg, #cdb276, #b3924f 60%, #96793c);
    box-shadow: inset 0 1px 0 rgba(255,246,210,.8), 0 4px 12px rgba(0,0,0,.45);
    color: #2c2008; }
  .comandos label { font-size: 12px; letter-spacing: 2px; text-transform: uppercase; }
  .linha-cmd { display: flex; gap: 9px; margin-top: 7px; flex-wrap: wrap; }
  .linha-cmd input { flex: 1 1 240px; padding: 9px 11px; border-radius: 3px;
    border: 1.5px solid #6d5527; background: #f6edd4; color: #2b2118;
    font-family: "Courier New", monospace; font-size: 13.5px; }
  .linha-cmd button { padding: 9px 16px; border-radius: 3px; cursor: pointer;
    border: 1.5px solid #4a3a14; color: #f6edd4; letter-spacing: 1px;
    font-family: Georgia, serif; font-size: 14px;
    background: linear-gradient(180deg, #5a4a28, #3d3016);
    box-shadow: 0 3px 0 #241a08, 0 6px 12px rgba(0,0,0,.4); }
  .linha-cmd button:active { transform: translateY(2px); box-shadow: 0 1px 0 #241a08; }
  .linha-cmd button.claro { color: #2c2008;
    background: linear-gradient(180deg, #e8d9a8, #c8a75e); }
  .comandos .nota { margin: 8px 0 0; font-size: 12.5px; font-style: italic; }
  .erro { display: none; margin-top: 10px; padding: 9px 12px; border-radius: 3px;
    background: #f3d9cf; border: 1.5px solid #8c2f1c; color: #6e2010;
    font-family: "Courier New", monospace; font-size: 13px; }

  /* ============ ficha de estação datilografada ============ */
  .ficha { position: relative; padding: 30px 26px 24px; color: #2b2118;
    border-radius: 2px; transform: rotate(.5deg);
    font-family: "Courier New", monospace;
    background:
      repeating-linear-gradient(0deg, transparent 0 25px, rgba(120,90,50,.15) 25px 26px),
      linear-gradient(178deg, #f8f0da, #f0e3c2 75%, #e9d8b2);
    box-shadow: 0 22px 44px rgba(0,0,0,.6), inset 0 0 55px rgba(150,110,55,.25); }
  .ficha::before { content: ""; position: absolute; top: -13px; left: 50%;
    width: 92px; height: 26px; transform: translateX(-50%) rotate(-1.5deg);
    background: rgba(216,196,140,.75); border-left: 2px dashed rgba(120,90,50,.4);
    border-right: 2px dashed rgba(120,90,50,.4); }
  .ficha h2 { margin: 0; font-size: 16px; letter-spacing: 2.5px; text-align: center;
    text-transform: uppercase; border-bottom: 3px double #8a6d3b; padding-bottom: 9px; }
  .ficha .cabecalho { font-size: 12.5px; line-height: 1.75; margin: 10px 0 4px;
    color: #4d3d24; word-break: break-all; }
  .carimbo { display: inline-block; margin: 8px 0 2px; padding: 3px 13px;
    border: 2.5px solid #8c2f1c; border-radius: 4px; color: #8c2f1c;
    font-size: 15px; font-weight: bold; letter-spacing: 2px;
    text-transform: uppercase; transform: rotate(-2.4deg); opacity: .9; }
  .carimbo.calmo { border-color: #3d6b4c; color: #3d6b4c; }
  .registro { display: block; width: 100%; text-align: left; cursor: pointer;
    background: none; border: none; border-bottom: 1px dotted rgba(120,90,50,.55);
    padding: 8px 3px 7px; font-family: inherit; font-size: 13px; color: #2b2118;
    line-height: 1.5; }
  .registro:hover { background: rgba(166,143,94,.16); }
  .registro.ativo { background: rgba(166,143,94,.30);
    box-shadow: inset 3px 0 0 #8c2f1c; }
  .registro .mag { font-weight: bold; }
  .registro .mag.alta { color: #8c2f1c; }
  .registro .nome { font-weight: bold; word-break: break-all; }
  .registro .classe { color: #6d5527; }
  .evidencia { margin: 14px 0 0; padding-top: 11px; font-size: 12.5px;
    line-height: 1.75; border-top: 3px double #8a6d3b; color: #3d2f1a; }
  .evidencia b { text-transform: uppercase; letter-spacing: 1.5px; font-size: 11.5px; }
  .evidencia .sugestao { color: #8c2f1c; font-weight: bold; }
  .ficha details { margin-top: 16px; font-size: 12.5px; }
  .ficha summary { cursor: pointer; letter-spacing: 1px; }
  .ficha textarea { width: 100%; height: 92px; margin-top: 8px; padding: 8px;
    font-family: inherit; font-size: 12px; border: 1.5px solid #a68f5e;
    background: #fdf8ea; color: #2b2118; border-radius: 3px; }
  .ficha select, .ficha .colar button { font-family: inherit; font-size: 12.5px;
    padding: 6px 10px; margin-top: 7px; border: 1.5px solid #6d5527;
    background: #f6edd4; color: #2b2118; border-radius: 3px; cursor: pointer; }
  .rodape { max-width: 1180px; margin: 20px auto 0; text-align: center;
    font-family: "Courier New", monospace; font-size: 12px; color: #b7a77f; }
</style>
</head>
<body>
<div class="sala">
  <section class="mesa" aria-label="Sismógrafo">
    <div class="base">
      <span class="parafuso" style="left:10px;top:10px"></span>
      <span class="parafuso" style="right:10px;top:10px"></span>
      <span class="parafuso" style="left:10px;bottom:10px"></span>
      <span class="parafuso" style="right:10px;bottom:10px"></span>
      <div class="placa">
        <h1>ARA 425 · TREMOR</h1>
        <p>__SLOGAN__</p>
      </div>
      <div class="aparelho">
        <div class="regua" id="regua" aria-label="Escala Richter de instabilidade">
          <span class="titulo">RICHTER</span>
          <span class="ponteiro" id="ponteiro" style="top:calc(100% - 34px)"></span>
        </div>
        <div class="tambor">
          <div class="eixo"></div>
          <div class="papel">
            <div class="legenda-papel" id="legenda">carregando o papel…</div>
            <svg id="traco" viewBox="0 0 720 330" preserveAspectRatio="none"
                 role="img" aria-label="Traço sísmico do teste selecionado"></svg>
          </div>
          <div class="disco esq"></div>
          <div class="disco dir"></div>
        </div>
      </div>
      <div class="rodape-aparelho">
        <span>tambor nº 425 · papel quadriculado · pico = falha</span>
        <span class="manivela" aria-hidden="true"></span>
        <span id="leitura">magnitude —</span>
      </div>
      <div class="comandos">
        <label for="caminho">Histórico local de execuções</label>
        <div class="linha-cmd">
          <input id="caminho" type="text" spellcheck="false"
                 placeholder="/caminho/para/historico.json · .csv · junit.xml · ou pasta">
          <button id="registrar" type="button">Registrar tremor</button>
          <button id="exemplo" type="button" class="claro">Exemplo da estação</button>
        </div>
        <p class="nota">A leitura é feita nesta máquina, pelo servidor local.
          Nenhum histórico sai daqui.</p>
        <div class="erro" id="erro" role="alert"></div>
      </div>
    </div>
  </section>

  <aside class="ficha" aria-label="Ficha de estação">
    <h2>Ficha de estação sísmica</h2>
    <div class="cabecalho" id="cabecalho">aguardando o primeiro registro…</div>
    <div id="carimbo"></div>
    <div id="registros"></div>
    <div class="evidencia" id="evidencia"></div>
    <details>
      <summary>colar histórico em vez de apontar arquivo</summary>
      <div class="colar">
        <textarea id="conteudo" spellcheck="false"
          placeholder='[{"teste":"test_x","resultado":"falhou","duracao_s":1.2,"commit":"abc123"}]'></textarea>
        <select id="formato">
          <option value="json">JSON</option>
          <option value="csv">CSV</option>
          <option value="xml">JUnit XML</option>
        </select>
        <button id="colar" type="button">Registrar texto colado</button>
      </div>
    </details>
  </aside>
</div>
<p class="rodape">ARA 425 Tremor · estação local em __HOST__:__PORTA__ ·
  clique numa linha da ficha para a agulha redesenhar aquele teste</p>

<script>
"use strict";
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g,
  c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let relatorio = null, selecionado = 0, animacao = null;

// marcas da régua Richter (0 embaixo, 9 no topo)
(function regua() {
  const r = $("regua");
  for (let m = 0; m <= 9; m++) {
    const d = document.createElement("span");
    d.className = "marca";
    d.style.bottom = "calc(26px + (100% - 64px) * " + (m / 9) + ")";
    d.innerHTML = "<b>" + m + "</b>";
    r.appendChild(d);
  }
})();

function pontosDoTraco(teste) {
  const serie = teste.serie, W = 720, base = 238, amp = 168;
  const passo = (W - 70) / Math.max(serie.length, 1);
  const durMax = Math.max(0.0001, ...serie.map(s => s.duracao_s || 0));
  const pts = [];
  serie.forEach((item, i) => {
    const x = 35 + passo * (i + 0.5);
    if (item.resultado === "falhou") {
      const h = amp * (0.45 + 0.55 * (item.duracao_s || 0) / durMax);
      pts.push([x - passo * 0.30, base], [x, base - h], [x + passo * 0.30, base]);
    } else if (item.resultado === "pulado") {
      pts.push([x, base]);
    } else {
      pts.push([x, base - amp * 0.07 * (item.duracao_s || 0) / durMax]);
    }
  });
  return { pts, base, serie, passo };
}

function desenhar(teste) {
  const { pts, base, serie, passo } = pontosDoTraco(teste);
  const svg = $("traco");
  const caminho = pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" ");
  let marcas = "";
  serie.forEach((item, i) => {
    const x = 35 + passo * (i + 0.5);
    if (item.resultado === "falhou") {
      const pico = pts.reduce((melhor, p) =>
        Math.abs(p[0] - x) < 1 ? p : melhor, [x, base]);
      marcas += '<circle cx="' + x.toFixed(1) + '" cy="' + pico[1].toFixed(1) +
        '" r="4" fill="#a33b26"/>';
    } else if (item.resultado === "pulado") {
      marcas += '<circle cx="' + x.toFixed(1) + '" cy="' + base +
        '" r="3.4" fill="none" stroke="#a68f5e" stroke-width="1.6"/>';
    }
  });
  // braço da agulha: pivô na torre à direita, ponta sobre o papel
  svg.innerHTML =
    '<line x1="24" y1="' + base + '" x2="696" y2="' + base +
      '" stroke="#a68f5e" stroke-width="1" stroke-dasharray="4 5"/>' +
    '<path id="linha" d="' + caminho + '" fill="none" stroke="#26355e" ' +
      'stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>' +
    marcas +
    '<g id="braco"><line id="haste" x1="706" y1="52" x2="35" y2="' + base +
      '" stroke="#3a3a3a" stroke-width="3.4" stroke-linecap="round"/>' +
    '<circle cx="706" cy="52" r="11" fill="#8a6d35" stroke="#4a3a14" stroke-width="2"/>' +
    '<circle id="ponta" cx="35" cy="' + base + '" r="4.6" fill="#a33b26"/></g>' +
    '<text x="688" y="' + (base + 26) + '" text-anchor="end" font-size="12" ' +
      'fill="#57452a" font-family="Courier New, monospace">sequência →</text>';
  // a agulha percorre o traço, revelando a tinta atrás dela
  const linha = svg.querySelector("#linha"), haste = svg.querySelector("#haste"),
        ponta = svg.querySelector("#ponta");
  const total = linha.getTotalLength();
  linha.style.strokeDasharray = total;
  if (animacao) cancelAnimationFrame(animacao);
  const inicio = performance.now(), duracao = 1500;
  const passoAnim = agora => {
    const t = Math.min(1, (agora - inicio) / duracao);
    linha.style.strokeDashoffset = total * (1 - t);
    const p = linha.getPointAtLength(total * t);
    haste.setAttribute("x2", p.x); haste.setAttribute("y2", p.y);
    ponta.setAttribute("cx", p.x); ponta.setAttribute("cy", p.y);
    if (t < 1) animacao = requestAnimationFrame(passoAnim);
  };
  animacao = requestAnimationFrame(passoAnim);
}

function mostrar(rel) {
  relatorio = rel;
  const r = rel.resumo;
  $("cabecalho").innerHTML =
    "origem ...... " + esc(rel.origem || "—") + "<br>" +
    "registros ... " + r.registros + " · testes " + r.testes +
    " · válidas " + r.execucoes_validas + "<br>" +
    "falhas ...... " + r.falhas + " (" + (r.taxa_falha_geral * 100).toFixed(1) + "%)" +
    " · em tremor " + r.em_tremor +
    (rel.erros && rel.erros.length
      ? "<br>arquivos com erro: " + rel.erros.map(esc).join("; ") : "");
  $("carimbo").innerHTML = r.quarentena.length
    ? '<span class="carimbo">Quarentena: ' + r.quarentena.length + "</span>"
    : '<span class="carimbo calmo">Sem quarentena</span>';
  $("registros").innerHTML = rel.testes.map((t, i) =>
    '<button type="button" class="registro" data-i="' + i + '">' +
    '<span class="mag' + (t.magnitude >= 5 ? " alta" : "") + '">M ' +
    t.magnitude.toFixed(2) + '</span> <span class="nome">' + esc(t.teste) +
    '</span><br><span class="classe">' + esc(t.classe) + " · " +
    t.falhas + "/" + t.validas + " falhas · " + t.alternancias +
    " alternâncias · " + esc(t.sugestao) + "</span></button>").join("");
  document.querySelectorAll(".registro").forEach(botao =>
    botao.addEventListener("click", () => selecionar(+botao.dataset.i)));
  selecionar(0);
}

function selecionar(i) {
  if (!relatorio || !relatorio.testes.length) return;
  selecionado = i;
  const t = relatorio.testes[i];
  document.querySelectorAll(".registro").forEach((b, j) =>
    b.classList.toggle("ativo", j === i));
  $("legenda").innerHTML = "traço de <b>" + esc(t.teste) + "</b> · " +
    t.validas + " execuções válidas";
  $("leitura").textContent = "magnitude " + t.magnitude.toFixed(2) +
    " · " + t.classe;
  $("ponteiro").style.top =
    "calc(100% - 33px - (100% - 64px) * " + (t.magnitude / 9) + ")";
  $("evidencia").innerHTML = "<b>Evidência — " + esc(t.teste) + "</b><br>" +
    t.evidencias.map(e => "· " + esc(e)).join("<br>") +
    '<br>sugestão: <span class="sugestao">' + esc(t.sugestao) + "</span>";
  desenhar(t);
}

function falhar(mensagem) {
  const caixa = $("erro");
  caixa.textContent = mensagem;
  caixa.style.display = "block";
}
async function pedir(url, opcoes) {
  $("erro").style.display = "none";
  try {
    const resp = await fetch(url, opcoes);
    const dados = await resp.json();
    if (!resp.ok) throw new Error(dados.erro || ("HTTP " + resp.status));
    mostrar(dados);
  } catch (e) { falhar("a agulha não registrou: " + e.message); }
}
$("exemplo").addEventListener("click", () => pedir("/api/exemplo"));
$("registrar").addEventListener("click", () => {
  const caminho = $("caminho").value.trim();
  if (!caminho) { falhar("informe o caminho do histórico local"); return; }
  pedir("/api/analisar", { method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ caminho }) });
});
$("caminho").addEventListener("keydown", e => {
  if (e.key === "Enter") $("registrar").click();
});
$("colar").addEventListener("click", () => {
  const conteudo = $("conteudo").value.trim();
  if (!conteudo) { falhar("cole o histórico antes de registrar"); return; }
  pedir("/api/analisar", { method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ conteudo, formato: $("formato").value }) });
});
pedir("/api/exemplo");
</script>
</body>
</html>
""".replace("__SLOGAN__", SLOGAN).replace("__HOST__", HOST) \
   .replace("__PORTA__", str(PORTA))

_ROTAS_GET = {"/", "/api/saude", "/api/exemplo"}
_ROTAS_POST = {"/api/analisar"}
_LIMITE_CORPO = 5 * 1024 * 1024


class Manipulador(BaseHTTPRequestHandler):
    server_version = "ARA425Tremor/1.0"

    def log_message(self, formato, *args):  # estação silenciosa
        pass

    def _json(self, codigo: int, dados: dict) -> None:
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo)

    def _erro(self, codigo: int, mensagem: str) -> None:
        self._json(codigo, {"erro": mensagem})

    def do_GET(self):
        rota = urlparse(self.path).path
        if rota == "/":
            corpo = PAGINA.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        elif rota == "/api/saude":
            self._json(200, {"ok": True, "nome": NOME, "slogan": SLOGAN,
                             "host": HOST, "porta": PORTA})
        elif rota == "/api/exemplo":
            self._json(200, relatorio_demo())
        elif rota in _ROTAS_POST:
            self._erro(405, "método não permitido: use POST")
        else:
            self._erro(404, f"rota não encontrada: {rota}")

    def do_POST(self):
        rota = urlparse(self.path).path
        if rota in _ROTAS_GET:
            return self._erro(405, "método não permitido: use GET")
        if rota not in _ROTAS_POST:
            return self._erro(404, f"rota não encontrada: {rota}")
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self._erro(400, "Content-Length inválido")
        if tamanho <= 0 or tamanho > _LIMITE_CORPO:
            return self._erro(400, "corpo vazio ou acima de 5 MiB")
        try:
            pedido = json.loads(self.rfile.read(tamanho).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self._erro(400, "corpo não é JSON válido")
        if not isinstance(pedido, dict):
            return self._erro(400, "esperado objeto JSON")

        caminho = pedido.get("caminho")
        conteudo = pedido.get("conteudo")
        if caminho:
            try:
                rel = escanear(str(caminho))
            except FileNotFoundError as exc:
                return self._erro(404, str(exc))
        elif conteudo:
            formato = str(pedido.get("formato") or "json")
            try:
                registros = ler_texto(str(conteudo), formato)
            except Exception as exc:
                return self._erro(400, f"histórico ilegível: {exc}")
            rel = analisar(registros, origem=f"texto colado ({formato})")
        else:
            return self._erro(400, "informe 'caminho' ou 'conteudo' + 'formato'")
        if not rel["resumo"]["registros"]:
            return self._erro(400, "nenhum registro de execução aproveitável")
        self._json(200, rel)

    def _metodo_nao_permitido(self):
        rota = urlparse(self.path).path
        if rota in _ROTAS_GET or rota in _ROTAS_POST:
            self._erro(405, f"método não permitido: {self.command}")
        else:
            self._erro(404, f"rota não encontrada: {rota}")

    do_PUT = do_DELETE = do_PATCH = do_HEAD = _metodo_nao_permitido


def criar_servidor(host: str = HOST, porta: int = PORTA) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, porta), Manipulador)


def servir() -> None:
    servidor = criar_servidor()
    print(f"{NOME} — {SLOGAN}")
    print(f"Estação em http://{HOST}:{PORTA} (só nesta máquina; Ctrl+C encerra)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nestação encerrada")
    finally:
        servidor.server_close()
