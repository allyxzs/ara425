"""ARA 425 Tremor — detector local de testes instáveis (flaky).

Lê históricos locais de execuções (JSON, CSV e JUnit XML simples) e, para
cada teste, mede taxa de falha, alternância passa/falha na sequência e no
mesmo commit, e instabilidade de duração. O resultado vira uma magnitude
na "escala Richter de instabilidade" (0 a 9), uma classificação e uma
sugestão de quarentena sempre acompanhada da evidência numérica.

100% local: nenhum dado sai da máquina, nenhuma rede é acessada.
Só biblioteca padrão do Python 3.
"""

from __future__ import annotations

import csv
import io
import json
import math
import statistics
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

NOME = "ARA 425 Tremor"
SLOGAN = "O teste que treme, o papel denuncia"
HOST = "127.0.0.1"
PORTA = 4250

# ---------------------------------------------------------------- resultados
_PASSOU = {"pass", "passed", "passou", "ok", "success", "sucesso", "verde"}
_FALHOU = {"fail", "failed", "failure", "falhou", "falha", "error", "erro",
           "broken", "vermelho"}
_PULADO = {"skip", "skipped", "pulado", "ignored", "ignorado", "disabled"}

_ALIASES = {
    "teste": ("teste", "test", "name", "nome", "id", "caso", "testcase"),
    "resultado": ("resultado", "status", "outcome", "result", "estado"),
    "duracao_s": ("duracao_s", "duracao", "duration_s", "duration", "time",
                  "tempo_s", "tempo", "elapsed"),
    "commit": ("commit", "sha", "revisao", "revision", "git_sha"),
    "sequencia": ("sequencia", "seq", "ordem", "run", "execucao", "index"),
}


def _normalizar_resultado(valor) -> str | None:
    if isinstance(valor, bool):
        return "passou" if valor else "falhou"
    texto = str(valor).strip().lower()
    if texto in _PASSOU:
        return "passou"
    if texto in _FALHOU:
        return "falhou"
    if texto in _PULADO:
        return "pulado"
    return None


def _pegar(registro: dict, campo: str):
    minusculas = {str(k).strip().lower(): v for k, v in registro.items()}
    for alias in _ALIASES[campo]:
        if alias in minusculas and minusculas[alias] not in (None, ""):
            return minusculas[alias]
    return None


def _registro(bruto: dict, ordem: int) -> dict | None:
    """Normaliza um registro bruto; devolve None se não for aproveitável."""
    teste = _pegar(bruto, "teste")
    resultado = _normalizar_resultado(_pegar(bruto, "resultado"))
    if not teste or resultado is None:
        return None
    try:
        duracao = float(str(_pegar(bruto, "duracao_s")).replace(",", "."))
    except (TypeError, ValueError):
        duracao = None
    if duracao is not None and (duracao < 0 or math.isnan(duracao)):
        duracao = None
    try:
        sequencia = int(float(str(_pegar(bruto, "sequencia"))))
    except (TypeError, ValueError):
        sequencia = ordem
    commit = _pegar(bruto, "commit")
    return {
        "teste": str(teste).strip(),
        "resultado": resultado,
        "duracao_s": duracao,
        "commit": str(commit).strip() if commit else None,
        "sequencia": sequencia,
        "ordem": ordem,
    }


# ------------------------------------------------------------------- parsers
def ler_json(texto: str) -> list[dict]:
    """JSON: lista de registros ou objeto com execucoes/runs/results/tests."""
    dados = json.loads(texto)
    if isinstance(dados, dict):
        for chave in ("execucoes", "execuções", "runs", "results",
                      "resultados", "tests", "testes", "registros"):
            if isinstance(dados.get(chave), list):
                dados = dados[chave]
                break
        else:
            dados = [dados]
    if not isinstance(dados, list):
        raise ValueError("JSON esperado: lista de registros de execução")
    saida = []
    for i, item in enumerate(dados):
        if isinstance(item, dict):
            reg = _registro(item, i)
            if reg:
                saida.append(reg)
    return saida


def ler_csv(texto: str) -> list[dict]:
    """CSV com cabeçalho; delimitador vírgula ou ponto-e-vírgula."""
    amostra = texto[:2048]
    delimitador = ";" if amostra.count(";") > amostra.count(",") else ","
    leitor = csv.DictReader(io.StringIO(texto), delimiter=delimitador)
    if not leitor.fieldnames:
        raise ValueError("CSV sem cabeçalho")
    saida = []
    for i, linha in enumerate(leitor):
        reg = _registro({k: v for k, v in linha.items() if k}, i)
        if reg:
            saida.append(reg)
    return saida


def ler_junit_xml(texto: str) -> list[dict]:
    """JUnit XML simples: testsuite(s) > testcase, failure/error/skipped.

    O commit pode vir de <property name="commit" value="..."/> na suíte.
    A ordem dos casos no arquivo vira a sequência (um arquivo = uma rodada;
    vários arquivos numa pasta são lidos em ordem alfabética de nome).
    """
    raiz = ET.fromstring(texto)
    suites = [raiz] if raiz.tag.endswith("testsuite") else \
        [e for e in raiz.iter() if e.tag.endswith("testsuite")]
    if not suites:
        suites = [raiz]
    saida, ordem = [], 0
    for suite in suites:
        commit = None
        for prop in suite.iter():
            if prop.tag.endswith("property") and \
                    prop.get("name", "").lower() in ("commit", "sha", "git_sha"):
                commit = prop.get("value")
        for caso in suite:
            if not caso.tag.endswith("testcase"):
                continue
            classe = (caso.get("classname") or "").strip()
            nome = (caso.get("name") or "").strip()
            teste = f"{classe}::{nome}" if classe and nome else (nome or classe)
            if not teste:
                continue
            resultado = "passou"
            for filho in caso:
                tag = filho.tag.rsplit("}", 1)[-1]
                if tag in ("failure", "error"):
                    resultado = "falhou"
                elif tag == "skipped" and resultado == "passou":
                    resultado = "pulado"
            reg = _registro({"teste": teste, "resultado": resultado,
                             "duracao_s": caso.get("time"),
                             "commit": commit}, ordem)
            ordem += 1
            if reg:
                saida.append(reg)
    return saida


_PARSERS = {".json": ler_json, ".csv": ler_csv, ".xml": ler_junit_xml}


def ler_texto(texto: str, formato: str) -> list[dict]:
    formato = formato.strip().lower().lstrip(".")
    parser = {"json": ler_json, "csv": ler_csv, "xml": ler_junit_xml,
              "junit": ler_junit_xml}.get(formato)
    if parser is None:
        raise ValueError(f"formato não suportado: {formato!r} "
                         "(use json, csv ou xml)")
    return parser(texto)


def ler_caminho(caminho: str | Path) -> tuple[list[dict], list[str]]:
    """Lê um arquivo ou uma pasta (recursivo, ordem alfabética).

    Devolve (registros, erros). Arquivos ilegíveis viram erro relatado,
    nunca exceção silenciosa nem parada da leitura dos demais.
    """
    alvo = Path(caminho).expanduser()
    if not alvo.exists():
        raise FileNotFoundError(f"caminho não encontrado: {alvo}")
    if alvo.is_file():
        arquivos = [alvo]
    else:
        arquivos = sorted(
            (p for p in alvo.rglob("*")
             if p.is_file() and p.suffix.lower() in _PARSERS
             and not any(parte.startswith(".") for parte in p.parts)),
            key=lambda p: str(p))
    registros, erros = [], []
    for arquivo in arquivos:
        parser = _PARSERS.get(arquivo.suffix.lower())
        if parser is None:
            erros.append(f"{arquivo.name}: extensão não suportada "
                         "(use .json, .csv ou .xml)")
            continue
        try:
            lidos = parser(arquivo.read_text(encoding="utf-8",
                                             errors="replace"))
        except Exception as exc:  # arquivo quebrado não derruba a estação
            erros.append(f"{arquivo.name}: {exc}")
            continue
        base = len(registros)
        for reg in lidos:  # sequência global preserva a ordem entre arquivos
            reg["ordem"] += base
            if reg["sequencia"] == reg["ordem"] - base:
                reg["sequencia"] += base
        registros.extend(lidos)
    return registros, erros


# ------------------------------------------------------------------- análise
def _magnitude(taxa_falha: float, taxa_alternancia: float,
               taxa_conflito: float, cv: float) -> float:
    """Escala Richter de instabilidade, 0–9.

    Pondera alternância (0,40), incerteza do resultado 4p(1-p) (0,25),
    conflito no mesmo commit (0,20) e variação de duração (0,15).
    Falhar sempre não é tremor: p=1 zera a incerteza e a alternância.
    """
    incerteza = 4 * taxa_falha * (1 - taxa_falha)
    bruto = (0.40 * taxa_alternancia + 0.25 * incerteza
             + 0.20 * taxa_conflito + 0.15 * min(cv, 1.0))
    return round(9 * bruto, 2)


def _classificar(magnitude: float, taxa_falha: float, validas: int) -> str:
    if validas < 3:
        return "poucos registros"
    if taxa_falha >= 0.9:
        return "quebrado"
    if magnitude < 1.0:
        return "estável"
    if magnitude < 3.0:
        return "tremor leve"
    if magnitude < 5.0:
        return "tremor moderado"
    if magnitude < 7.0:
        return "tremor forte"
    return "tremor severo"


def analisar_teste(teste: str, registros: list[dict]) -> dict:
    ordenados = sorted(registros, key=lambda r: (r["sequencia"], r["ordem"]))
    validos = [r for r in ordenados if r["resultado"] != "pulado"]
    pulados = len(ordenados) - len(validos)
    passes = sum(1 for r in validos if r["resultado"] == "passou")
    falhas = len(validos) - passes
    taxa_falha = falhas / len(validos) if validos else 0.0

    alternancias = sum(1 for a, b in zip(validos, validos[1:])
                       if a["resultado"] != b["resultado"])
    taxa_alternancia = (alternancias / (len(validos) - 1)
                        if len(validos) > 1 else 0.0)

    por_commit: dict[str, set] = defaultdict(set)
    for r in validos:
        if r["commit"]:
            por_commit[r["commit"]].add(r["resultado"])
    conflitos = sorted(c for c, res in por_commit.items() if len(res) > 1)
    taxa_conflito = len(conflitos) / len(por_commit) if por_commit else 0.0

    duracoes = [r["duracao_s"] for r in validos if r["duracao_s"] is not None]
    media = statistics.fmean(duracoes) if duracoes else None
    desvio = statistics.pstdev(duracoes) if len(duracoes) > 1 else 0.0
    cv = desvio / media if media else 0.0

    magnitude = _magnitude(taxa_falha, taxa_alternancia, taxa_conflito, cv)
    classe = _classificar(magnitude, taxa_falha, len(validos))

    if classe == "quebrado":
        sugestao = "corrigir ou remover — falha quase sempre, não é flaky"
    elif magnitude >= 5.0 or (len(conflitos) >= 2 and taxa_alternancia >= 0.5):
        sugestao = "quarentena recomendada"
    elif magnitude >= 3.0:
        sugestao = "isolar em job separado e observar"
    elif taxa_falha >= 0.25:
        sugestao = "investigar — falha frequente, ainda que em blocos"
    elif classe == "poucos registros":
        sugestao = "coletar mais execuções antes de julgar"
    else:
        sugestao = "manter na suíte"

    evidencias = [
        f"{falhas} falhas em {len(validos)} execuções válidas "
        f"(taxa de falha {taxa_falha:.1%})",
        f"{alternancias} alternâncias passa/falha em "
        f"{max(len(validos) - 1, 0)} transições "
        f"({taxa_alternancia:.1%})",
    ]
    if por_commit:
        evidencias.append(
            f"{len(conflitos)} de {len(por_commit)} commits com passa e "
            f"falha no mesmo código"
            + (f" (ex.: {conflitos[0]})" if conflitos else ""))
    if media is not None:
        evidencias.append(
            f"duração média {media:.2f}s, desvio {desvio:.2f}s "
            f"(coeficiente de variação {cv:.2f})")
    if pulados:
        evidencias.append(f"{pulados} execuções puladas, fora das taxas")

    return {
        "teste": teste,
        "execucoes": len(ordenados),
        "validas": len(validos),
        "passes": passes,
        "falhas": falhas,
        "pulados": pulados,
        "taxa_falha": round(taxa_falha, 4),
        "alternancias": alternancias,
        "taxa_alternancia": round(taxa_alternancia, 4),
        "commits": len(por_commit),
        "commits_conflitantes": conflitos,
        "taxa_conflito": round(taxa_conflito, 4),
        "duracao_media_s": round(media, 4) if media is not None else None,
        "duracao_desvio_s": round(desvio, 4),
        "duracao_min_s": round(min(duracoes), 4) if duracoes else None,
        "duracao_max_s": round(max(duracoes), 4) if duracoes else None,
        "cv_duracao": round(cv, 4),
        "magnitude": magnitude,
        "classe": classe,
        "sugestao": sugestao,
        "evidencias": evidencias,
        "serie": [{"sequencia": r["sequencia"], "resultado": r["resultado"],
                   "duracao_s": r["duracao_s"], "commit": r["commit"]}
                  for r in ordenados],
    }


def analisar(registros: list[dict], erros: list[str] | None = None,
             origem: str = "") -> dict:
    por_teste: dict[str, list[dict]] = defaultdict(list)
    for reg in registros:
        por_teste[reg["teste"]].append(reg)
    testes = sorted((analisar_teste(nome, regs)
                     for nome, regs in por_teste.items()),
                    key=lambda t: (-t["magnitude"], t["teste"]))
    validas = sum(t["validas"] for t in testes)
    falhas = sum(t["falhas"] for t in testes)
    quarentena = [t["teste"] for t in testes
                  if t["sugestao"] == "quarentena recomendada"]
    return {
        "nome": NOME,
        "slogan": SLOGAN,
        "origem": origem,
        "resumo": {
            "registros": len(registros),
            "testes": len(testes),
            "execucoes_validas": validas,
            "falhas": falhas,
            "taxa_falha_geral": round(falhas / validas, 4) if validas else 0.0,
            "em_tremor": sum(1 for t in testes if t["magnitude"] >= 3.0),
            "quarentena": quarentena,
            "maior_magnitude": testes[0]["magnitude"] if testes else 0.0,
            "teste_mais_instavel": testes[0]["teste"] if testes else None,
        },
        "testes": testes,
        "erros": erros or [],
    }


def escanear(caminho: str | Path) -> dict:
    registros, erros = ler_caminho(caminho)
    return analisar(registros, erros, origem=str(caminho))


# ------------------------------------------------------- exemplo determinístico
def registros_exemplo() -> list[dict]:
    """Histórico embutido, fixo: a mesma estação, o mesmo papel, sempre."""
    registros: list[dict] = []

    def serie(teste, resultados, duracoes, commits):
        for i, (res, dur, com) in enumerate(zip(resultados, duracoes, commits)):
            registros.append({"teste": teste, "resultado": res,
                              "duracao_s": dur, "commit": com,
                              "sequencia": i + 1, "ordem": len(registros)})

    # Alterna a cada rodada, sempre no mesmo commit aos pares: tremor severo.
    serie("test_login_expira_sessao",
          ["passou", "falhou"] * 10,
          [0.80, 2.40] * 10,
          [f"a{i // 2:02d}c3d" for i in range(20)])
    # Falha isolada a cada quatro rodadas: tremor moderado.
    serie("test_pagamento_cartao",
          (["passou"] * 3 + ["falhou"]) * 5,
          [1.10, 1.15, 1.05, 3.30] * 5,
          [f"b{i:02d}e7f" for i in range(20)])
    # Metade falha, em blocos: instável, mas alterna pouco.
    serie("test_cache_expira",
          ["passou"] * 5 + ["falhou"] * 5 + ["passou"] * 5 + ["falhou"] * 5,
          [0.50] * 20,
          [f"c{i:02d}a1b" for i in range(20)])
    # Sempre passa, mas a duração oscila muito: tremor só no relógio.
    serie("test_upload_grande",
          ["passou"] * 12,
          [2.0, 9.0] * 6,
          [f"d{i:02d}f2e" for i in range(12)])
    # Falha sempre: quebrado, não flaky — magnitude baixa de propósito.
    serie("test_relatorio_mensal",
          ["falhou"] * 10,
          [0.40] * 10,
          [f"e{i:02d}9c8" for i in range(10)])
    # O controle da estação: estável, duração quase constante.
    serie("test_busca_ordenacao",
          ["passou"] * 20,
          [0.30, 0.32] * 10,
          [f"f{i:02d}4d6" for i in range(20)])
    return registros


def relatorio_demo() -> dict:
    return analisar(registros_exemplo(), origem="exemplo embutido")


def texto_relatorio(rel: dict) -> str:
    r = rel["resumo"]
    linhas = [
        f"{NOME} — {SLOGAN}",
        f"Origem: {rel['origem'] or '—'}",
        f"Registros: {r['registros']} · testes: {r['testes']} · "
        f"válidas: {r['execucoes_validas']} · falhas: {r['falhas']} "
        f"({r['taxa_falha_geral']:.1%})",
        f"Em tremor (magnitude ≥ 3): {r['em_tremor']} · "
        f"quarentena: {len(r['quarentena'])}",
        "",
    ]
    for t in rel["testes"]:
        linhas.append(
            f"M {t['magnitude']:.2f}  {t['classe']:<16} {t['teste']}")
        linhas.append(f"        sugestão: {t['sugestao']}")
        for ev in t["evidencias"]:
            linhas.append(f"        · {ev}")
    for erro in rel["erros"]:
        linhas.append(f"! {erro}")
    return "\n".join(linhas) + "\n"
