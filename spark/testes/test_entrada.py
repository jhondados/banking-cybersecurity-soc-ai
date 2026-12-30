"""Os dados de um banco entram com os nomes dele, e nenhum dado de conta sai."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "spark")]
import plugar  # noqa: E402
from soc_spark import entrada  # noqa: E402
from soc_spark.sessao import abre  # noqa: E402

CHAVE = "chave-so-para-o-teste"


class Entrada(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = abre(2, "1g")
        cls.s.conf.set("spark.sql.shuffle.partitions", "2")
        cls.t = tempfile.TemporaryDirectory()
        cls.p = Path(cls.t.name)
        cls.cfg = plugar.exemplo(cls.p, 20000, 9000)
        cls.r = plugar.mapa(cls.s, cls.p / "config.json", CHAVE)

    @classmethod
    def tearDownClass(cls):
        cls.t.cleanup()

    def test_cada_erro_do_exemplo_tem_o_seu_motivo(self):
        self.assertEqual(self.r["recusas"], {
            "contas: conta repetida": 1, "contas: município fora da lista do IBGE": 1, "ocorrencias: ocorrência repetida": 2, "ocorrencias: data que não entendi": 1,
            "ocorrencias: tipo de golpe sem correspondência": 1, "ocorrencias: conta desconhecida": 1, "ocorrencias: fora dos três anos": 1, "ocorrencias: valor que não entendi": 1})
        self.assertEqual((self.r["contas_boas"], self.r["ocorrencias_boas"]), (20000, 9000))

    def test_cidade_com_poucos_clientes_nao_aparece(self):
        self.assertGreater(self.r["municipios_escondidos"], 0)
        self.assertLess(self.r["clientes_no_mapa"], 20000)
        self.assertLess(self.r["tentativas"], 9000)

    def test_o_mapa_avisa_que_os_dados_sao_do_banco_e_nao_leva_contas(self):
        d = self.p / "mapa" / "dados"
        self.assertEqual(json.loads((d / "golpes.json").read_text(encoding="utf-8"))["origem"], "banco")
        self.assertFalse(list((self.p / "mapa").rglob("*.csv")))

    def test_coluna_errada_explica_o_que_corrigir(self):
        ruim = json.loads(json.dumps(self.cfg))
        ruim["contas"]["colunas"]["conta"] = "CONTA"
        with self.assertRaisesRegex(entrada.ErroDeEntrada, "não achei a coluna CONTA.*NR_CONTA"):
            entrada.abre(self.s, ruim["contas"], "contas", str(self.p))

    def test_sem_chave_ou_com_minimo_baixo_nada_roda(self):
        for cfg, chave, erro in ((self.cfg, "", "SOC_CHAVE"), ({**self.cfg, "minimo_clientes": 1}, CHAVE, "minimo_clientes")):
            with self.assertRaisesRegex(entrada.ErroDeEntrada, erro):
                entrada.confere_config(cfg, chave)


if __name__ == "__main__":
    unittest.main(verbosity=2)
