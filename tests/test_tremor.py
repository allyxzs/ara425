"""Testes do ARA 425 Tremor: núcleo, parsers, CLI, API e gráfico."""

import contextlib
import io
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from cli import main as cli_main  # noqa: E402
from grafico import gerar_svg  # noqa: E402
from tremor import analisar, escanear, ler_csv, ler_json, ler_junit_xml, \
    ler_texto, relatorio_demo  # noqa: E402
from web import criar_servidor  # noqa: E402


def por_nome(rel):
    return {t["teste"]: t for t in rel["testes"]}


class TestExemploAncora(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rel = relatorio_demo()
        cls.testes = por_nome(cls.rel)

    def test_resumo(self):
        r = self.rel["resumo"]
        self.assertEqual(r["registros"], 102)
        self.assertEqual(r["testes"], 6)
        self.assertEqual(r["execucoes_validas"], 102)
        self.assertEqual(r["falhas"], 35)
        self.assertEqual(r["taxa_falha_geral"], 0.3431)
        self.assertEqual(r["em_tremor"], 2)
        self.assertEqual(r["quarentena"], ["test_login_expira_sessao"])
        self.assertEqual(r["maior_magnitude"], 8.33)
        self.assertEqual(r["teste_mais_instavel"], "test_login_expira_sessao")

    def test_login_tremor_severo(self):
        t = self.testes["test_login_expira_sessao"]
        self.assertEqual(t["magnitude"], 8.33)
        self.assertEqual(t["classe"], "tremor severo")
        self.assertEqual(t["sugestao"], "quarentena recomendada")
        self.assertEqual(t["taxa_falha"], 0.5)
        self.assertEqual(t["alternancias"], 19)
        self.assertEqual(t["taxa_alternancia"], 1.0)
        self.assertEqual(len(t["commits_conflitantes"]), 10)
        self.assertEqual(t["taxa_conflito"], 1.0)
        self.assertEqual(t["duracao_media_s"], 1.6)
        self.assertEqual(t["cv_duracao"], 0.5)
        self.assertTrue(any("mesmo código" in e for e in t["evidencias"]))

    def test_pagamento_moderado(self):
        t = self.testes["test_pagamento_cartao"]
        self.assertEqual(t["magnitude"], 4.17)
        self.assertEqual(t["classe"], "tremor moderado")
        self.assertEqual(t["sugestao"], "isolar em job separado e observar")
        self.assertEqual(t["taxa_falha"], 0.25)
        self.assertEqual(t["alternancias"], 9)

    def test_cache_em_blocos(self):
        t = self.testes["test_cache_expira"]
        self.assertEqual(t["magnitude"], 2.82)
        self.assertEqual(t["alternancias"], 3)
        self.assertIn("investigar", t["sugestao"])

    def test_quebrado_nao_e_flaky(self):
        t = self.testes["test_relatorio_mensal"]
        self.assertEqual(t["magnitude"], 0.0)
        self.assertEqual(t["classe"], "quebrado")
        self.assertIn("não é flaky", t["sugestao"])

    def test_estavel_e_duracao_instavel(self):
        busca = self.testes["test_busca_ordenacao"]
        self.assertEqual(busca["magnitude"], 0.04)
        self.assertEqual(busca["classe"], "estável")
        upload = self.testes["test_upload_grande"]
        self.assertEqual(upload["falhas"], 0)
        self.assertEqual(upload["magnitude"], 0.86)
        self.assertEqual(upload["cv_duracao"], 0.6364)

    def test_ordenado_por_magnitude(self):
        magnitudes = [t["magnitude"] for t in self.rel["testes"]]
        self.assertEqual(magnitudes, sorted(magnitudes, reverse=True))

    def test_deterministico(self):
        self.assertEqual(relatorio_demo(), self.rel)


class TestParsers(unittest.TestCase):
    def test_json_aliases_ingles(self):
        regs = ler_json(json.dumps([
            {"test": "t1", "status": "passed", "duration": 0.5,
             "sha": "abc", "run": 1},
            {"test": "t1", "status": "failed", "duration": 1.5,
             "sha": "abc", "run": 2},
            {"test": "t2", "status": "skipped"},
            {"sem": "campos"},
        ]))
        self.assertEqual(len(regs), 3)
        rel = analisar(regs)
        t1 = por_nome(rel)["t1"]
        self.assertEqual(t1["commits_conflitantes"], ["abc"])
        self.assertEqual(por_nome(rel)["t2"]["pulados"], 1)

    def test_json_objeto_com_execucoes(self):
        regs = ler_json('{"execucoes": [{"teste": "t", "resultado": "ok"}]}')
        self.assertEqual(regs[0]["resultado"], "passou")

    def test_csv_ponto_e_virgula_decimal_com_virgula(self):
        regs = ler_csv("teste;resultado;duracao_s;commit\n"
                       "t1;passou;0,9;abc\nt1;falhou;2,7;abc\n")
        self.assertEqual([r["duracao_s"] for r in regs], [0.9, 2.7])

    def test_csv_virgula(self):
        regs = ler_csv("test,status,duration\nt1,passed,0.5\n")
        self.assertEqual(regs[0]["teste"], "t1")

    def test_junit_xml(self):
        regs = ler_junit_xml(
            '<testsuites><testsuite name="s">'
            '<properties><property name="commit" value="abc123"/></properties>'
            '<testcase classname="mod" name="test_a" time="1.2">'
            '<failure message="x"/></testcase>'
            '<testcase classname="mod" name="test_b" time="0.3"/>'
            '<testcase classname="mod" name="test_c"><skipped/></testcase>'
            '<testcase classname="mod" name="test_d"><error/></testcase>'
            "</testsuite></testsuites>")
        self.assertEqual([r["teste"] for r in regs],
                         ["mod::test_a", "mod::test_b", "mod::test_c",
                          "mod::test_d"])
        self.assertEqual([r["resultado"] for r in regs],
                         ["falhou", "passou", "pulado", "falhou"])
        self.assertTrue(all(r["commit"] == "abc123" for r in regs))

    def test_formato_invalido(self):
        with self.assertRaises(ValueError):
            ler_texto("qualquer", "yaml")

    def test_exemplos_do_repositorio(self):
        rel = escanear(RAIZ / "exemplos" / "historico.json")
        cupom = por_nome(rel)["test_checkout_cupom"]
        self.assertEqual(cupom["alternancias"], 5)
        self.assertEqual(len(cupom["commits_conflitantes"]), 3)
        rel_csv = escanear(RAIZ / "exemplos" / "historico.csv")
        self.assertEqual(rel_csv["resumo"]["registros"], 6)
        rel_xml = escanear(RAIZ / "exemplos" / "junit.xml")
        self.assertEqual(rel_xml["resumo"]["registros"], 3)
        self.assertEqual(rel_xml["resumo"]["falhas"], 1)


class TestPasta(unittest.TestCase):
    def test_pasta_recursiva_com_erro_relatado(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "a.json").write_text(json.dumps([
                {"teste": "t", "resultado": "passou", "sequencia": 1}]),
                encoding="utf-8")
            (base / "sub").mkdir()
            (base / "sub" / "b.csv").write_text(
                "teste,resultado,sequencia\nt,falhou,2\n", encoding="utf-8")
            (base / "quebrado.json").write_text("{não é json",
                                                encoding="utf-8")
            (base / "ignorar.txt").write_text("t,passou", encoding="utf-8")
            rel = escanear(base)
            self.assertEqual(rel["resumo"]["registros"], 2)
            self.assertEqual(len(rel["erros"]), 1)
            self.assertIn("quebrado.json", rel["erros"][0])
            t = rel["testes"][0]
            self.assertEqual(t["alternancias"], 1)

    def test_caminho_inexistente(self):
        with self.assertRaises(FileNotFoundError):
            escanear("/nao/existe/mesmo.json")


class TestGrafico(unittest.TestCase):
    def test_byte_a_byte_com_o_asset(self):
        asset = (RAIZ / "assets" / "grafico.svg").read_text(encoding="utf-8")
        self.assertEqual(gerar_svg(), asset)

    def test_conteudo(self):
        svg = gerar_svg()
        self.assertIn("test_login_expira_sessao", svg)
        self.assertIn("M 8.33", svg)
        self.assertIn("RICHTER", svg)


def cli_silencioso(*args):
    with contextlib.redirect_stdout(io.StringIO()), \
            contextlib.redirect_stderr(io.StringIO()):
        return cli_main(list(args))


class TestCli(unittest.TestCase):
    def test_demo_e_help(self):
        self.assertEqual(cli_silencioso("demo"), 0)
        self.assertEqual(cli_silencioso("demo", "--json"), 0)
        self.assertEqual(cli_silencioso("help"), 0)

    def test_scan_e_erros(self):
        alvo = str(RAIZ / "exemplos" / "historico.json")
        self.assertEqual(cli_silencioso("scan", alvo), 0)
        self.assertEqual(cli_silencioso("scan", alvo, "--json"), 0)
        self.assertEqual(cli_silencioso("scan"), 2)
        self.assertEqual(cli_silencioso("scan", "/nao/existe.json"), 1)
        self.assertEqual(cli_silencioso("comando-inventado"), 2)

    def test_grafico_para_destino(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "g.svg"
            self.assertEqual(cli_silencioso("grafico", str(destino)), 0)
            self.assertEqual(destino.read_text(encoding="utf-8"), gerar_svg())


class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor("127.0.0.1", 0)
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever,
                                   daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def pedir(self, rota, metodo="GET", corpo=None):
        dados = json.dumps(corpo).encode() if corpo is not None else None
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}{rota}", data=dados,
            method=metodo,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8")

    def test_pagina_e_saude(self):
        codigo, corpo = self.pedir("/")
        self.assertEqual(codigo, 200)
        self.assertIn("ARA 425", corpo)
        self.assertIn("Ficha de estação", corpo)
        self.assertNotIn("http://cdn", corpo)
        self.assertNotIn("https://cdn", corpo)
        codigo, corpo = self.pedir("/api/saude")
        self.assertEqual(codigo, 200)
        self.assertTrue(json.loads(corpo)["ok"])

    def test_exemplo(self):
        codigo, corpo = self.pedir("/api/exemplo")
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(corpo)["resumo"]["registros"], 102)

    def test_analisar_caminho_e_conteudo(self):
        codigo, corpo = self.pedir(
            "/api/analisar", "POST",
            {"caminho": str(RAIZ / "exemplos" / "historico.json")})
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(corpo)["resumo"]["testes"], 2)
        codigo, corpo = self.pedir(
            "/api/analisar", "POST",
            {"conteudo": "teste,resultado\nt,passou\nt,falhou\n",
             "formato": "csv"})
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(corpo)["resumo"]["registros"], 2)

    def test_erros_400_404_405(self):
        self.assertEqual(self.pedir("/nada")[0], 404)
        self.assertEqual(self.pedir("/api/analisar")[0], 405)
        self.assertEqual(self.pedir("/api/exemplo", "POST", {})[0], 405)
        self.assertEqual(self.pedir("/", "DELETE")[0], 405)
        self.assertEqual(self.pedir("/api/analisar", "POST", {})[0], 400)
        self.assertEqual(self.pedir(
            "/api/analisar", "POST",
            {"caminho": "/nao/existe.json"})[0], 404)
        self.assertEqual(self.pedir(
            "/api/analisar", "POST",
            {"conteudo": "{quebrado", "formato": "json"})[0], 400)
        self.assertEqual(self.pedir(
            "/api/analisar", "POST",
            {"conteudo": "[]", "formato": "json"})[0], 400)


if __name__ == "__main__":
    unittest.main()
