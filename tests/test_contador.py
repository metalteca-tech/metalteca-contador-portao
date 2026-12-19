import unittest

from contador_portao.contador import ContadorLinha, Deteccao, MonitorRuido


def atravessar(contador, rotulo, x, ys, t0, passo=0.4):
    eventos = []
    for i, y in enumerate(ys):
        eventos += contador.atualizar([Deteccao(rotulo, (x, y))],
                                      agora=t0 + i * passo)
    return eventos


class TestContador(unittest.TestCase):
    def test_pessoa_entra_e_sai(self):
        c = ContadorLinha(limite=6)
        ev = atravessar(c, "person", 0.5, [0.30, 0.45, 0.65, 0.80], 0)
        self.assertEqual([e.tipo for e in ev], ["entrou"])
        self.assertEqual(c.dentro(), 1)
        ev = atravessar(c, "person", 0.5, [0.80, 0.65, 0.45, 0.30], 10)
        self.assertEqual([e.tipo for e in ev], ["saiu"])
        self.assertEqual(c.dentro(), 0)

    def test_carro_conta_separado(self):
        c = ContadorLinha(limite=6)
        atravessar(c, "car", 0.5, [0.30, 0.45, 0.65, 0.80], 0)
        self.assertEqual(c.dentro("car"), 1)
        self.assertEqual(c.dentro("person"), 0)

    def test_sem_cruzar_nao_conta(self):
        c = ContadorLinha(limite=6)
        ev = atravessar(c, "person", 0.5, [0.30, 0.40, 0.35, 0.42], 0)
        self.assertEqual(ev, [])
        self.assertEqual(c.dentro(), 0)

    def test_fora_do_segmento_nao_conta(self):
        # Linha vai de x=0.15 a 0.85; cruzar em x=0.95 e fora do portao.
        c = ContadorLinha(limite=6)
        ev = atravessar(c, "person", 0.95, [0.30, 0.45, 0.65, 0.80], 0)
        self.assertEqual(ev, [])

    def test_limite_alerta_uma_vez_e_rearma(self):
        c = ContadorLinha(limite=2)
        tipos = []
        for i, x in enumerate((0.30, 0.50, 0.70)):
            tipos += [e.tipo for e in atravessar(
                c, "person", x, [0.30, 0.45, 0.65, 0.80], i * 10)]
        self.assertEqual(tipos.count("limite"), 1)
        self.assertEqual(c.dentro(), 3)
        atravessar(c, "person", 0.30, [0.80, 0.65, 0.45, 0.30], 100)
        tipos = [e.tipo for e in atravessar(
            c, "person", 0.30, [0.30, 0.45, 0.65, 0.80], 200)]
        self.assertIn("limite", tipos)

    def test_inverter_sentido(self):
        c = ContadorLinha(limite=6, inverter=True)
        ev = atravessar(c, "person", 0.5, [0.30, 0.45, 0.65, 0.80], 0)
        self.assertEqual([e.tipo for e in ev], ["saiu"])

    def test_duas_pessoas_ao_mesmo_tempo(self):
        c = ContadorLinha(limite=6)
        for i, y in enumerate([0.30, 0.45, 0.65, 0.80]):
            c.atualizar([Deteccao("person", (0.35, y)),
                         Deteccao("person", (0.65, y))], agora=i * 0.4)
        self.assertEqual(c.dentro(), 2)


class TestRuido(unittest.TestCase):
    def test_alerta_so_sustentado(self):
        m = MonitorRuido(limite_db=85, sustentado_s=30)
        self.assertFalse(m.atualizar(90, agora=0))
        self.assertFalse(m.atualizar(90, agora=20))
        self.assertTrue(m.atualizar(90, agora=31))
        self.assertFalse(m.atualizar(90, agora=60))  # cooldown

    def test_abaixo_do_limite_reseta(self):
        m = MonitorRuido(limite_db=85, sustentado_s=30)
        m.atualizar(90, agora=0)
        m.atualizar(60, agora=10)
        self.assertFalse(m.atualizar(90, agora=45))


if __name__ == "__main__":
    unittest.main()
