import io
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory

from auditor import auditar, main


BASE = Path(__file__).resolve().parent
POOL = """ip dhcp pool A
 network 192.168.1.0 255.255.255.0
 default-router 192.168.1.1
"""


class TestAuditor(unittest.TestCase):
    def test_cinco_lans(self):
        alertas = auditar((BASE / "antes.txt").read_text(encoding="utf-8"))
        self.assertEqual(len(alertas), 5)
        for n in range(1, 6):
            self.assertIn(f"LAN{n} — gateway 192.168.{n}.1 — sem exclusão explícita no DHCP", alertas)
        self.assertEqual(auditar((BASE / "depois.txt").read_text(encoding="utf-8")), [])

    def test_intervalo_inclusivo(self):
        texto = "ip dhcp excluded-address 192.168.1.1 192.168.1.9\n"
        self.assertEqual(auditar(texto + POOL.strip() + " 192.168.1.9"), [])

    def test_segundo_gateway_nao_coberto(self):
        avisos = auditar(POOL.strip() + " 192.168.1.10\nip dhcp excluded-address 192.168.1.1")
        self.assertEqual(len(avisos), 1)
        self.assertIn("192.168.1.10", avisos[0])

    def test_gateway_invalido(self):
        for ip in ("192.168.1.0", "192.168.1.255", "192.168.2.1"):
            with self.subTest(ip=ip):
                texto = POOL.replace("192.168.1.1", ip) + f"ip dhcp excluded-address {ip}"
                self.assertEqual(len(auditar(texto)), 1)

    def test_sobreposicao(self):
        texto = POOL + POOL.replace("pool A", "pool B").replace("255.255.255.0", "255.255.255.128")
        self.assertIn("sobrepostas", auditar(texto)[-1])

    def test_bloco_incompleto(self):
        self.assertEqual(len(auditar("ip dhcp pool A")), 2)

    def test_entrada_invalida(self):
        for texto in ("", POOL + "dns-server 1.1.1.1", POOL + POOL,
                      POOL + "ip dhcp excluded-address 10.0.0.2 10.0.0.1",
                      POOL.replace("1.0 ", "1.3 "), POOL.replace("255.0", "255.254"),
                      POOL + "!\nnetwork 10.0.0.0 255.0.0.0", POOL + "default-router 10.0.0.1"):
            with self.subTest(texto=texto):
                with self.assertRaises(ValueError):
                    auditar(texto)

    def test_codigos_de_saida(self):
        with TemporaryDirectory() as pasta, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main([str(BASE / "antes.txt")]), 1)
            self.assertEqual(main([str(BASE / "depois.txt")]), 0)
            self.assertEqual(main([str(Path(pasta) / "ausente.txt")]), 2)


if __name__ == "__main__":
    unittest.main()
