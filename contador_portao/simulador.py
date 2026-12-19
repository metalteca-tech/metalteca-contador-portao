"""Simulador sem camera: prova a logica com trajetorias sinteticas.

Uso: python3 -m contador_portao.simulador
"""
from .contador import ContadorLinha, Deteccao


def rodar() -> None:
    eventos = []
    contador = ContadorLinha(limite=2, ao_evento=eventos.append)
    # 3 pessoas entram (y 0.30 -> 0.80 cruzando a linha em y=0.55), 1 sai.
    t = 0.0
    for x in (0.30, 0.50, 0.70):
        for y in (0.30, 0.45, 0.65, 0.80):
            contador.atualizar([Deteccao("person", (x, y))], agora=t)
            t += 0.4
        t += 3.0
    for y in (0.80, 0.65, 0.45, 0.30):
        contador.atualizar([Deteccao("person", (0.30, y))], agora=t)
        t += 0.4
    for e in eventos:
        print(f"{e.tipo:7s} {e.rotulo:7s} dentro={e.dentro}")
    print(f"entraram={contador.entraram} sairam={contador.sairam} "
          f"dentro={contador.dentro()}")


if __name__ == "__main__":
    rodar()
