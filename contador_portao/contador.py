"""Logica de contagem por cruzamento de linha, sem dependencia de camera.

A deteccao (pessoa/carro) vem de fora: Frigate, YOLO ou o simulador.
Este modulo so acompanha os centros das caixas, detecta o cruzamento
da linha do portao e mantem entrou/saiu/dentro + alerta de limite.
Sem reconhecimento facial e sem leitura de placa: so posicao e rotulo.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional

Ponto = tuple[float, float]


@dataclass(frozen=True)
class Deteccao:
    rotulo: str  # "person" ou "car" (padrao Frigate/COCO)
    centro: Ponto  # coordenadas normalizadas 0..1 (x, y)
    confianca: float = 1.0


@dataclass(frozen=True)
class Evento:
    tipo: str  # "entrou", "saiu" ou "limite"
    rotulo: str
    dentro: int
    quando: float


@dataclass
class _Trilha:
    rotulo: str
    centro: Ponto
    vista_em: float
    cruzou_em: float = -1e9


def _intersectam(p1: Ponto, p2: Ponto, p3: Ponto, p4: Ponto) -> bool:
    def cruz(a: Ponto, b: Ponto, c: Ponto) -> float:
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    d1, d2 = cruz(p3, p4, p1), cruz(p3, p4, p2)
    d3, d4 = cruz(p1, p2, p3), cruz(p1, p2, p4)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


class ContadorLinha:
    """Conta cruzamentos de uma linha de contagem no portao.

    linha: ((x1, y1), (x2, y2)) normalizada. O sentido "entrou" e o
    cruzamento no sentido da normal (-dy, dx) da linha; use
    inverter=True se na sua camera entrar for o sentido contrario.
    """

    def __init__(
        self,
        linha: tuple[Ponto, Ponto] = ((0.15, 0.55), (0.85, 0.55)),
        limite: int = 6,
        inverter: bool = False,
        distancia_max: float = 0.30,
        expira_s: float = 2.0,
        intervalo_min_s: float = 1.0,
        ao_evento: Optional[Callable[[Evento], None]] = None,
    ) -> None:
        if limite < 0:
            raise ValueError("limite nao pode ser negativo")
        self.linha = linha
        self.limite = limite
        self.inverter = inverter
        self.distancia_max = distancia_max
        self.expira_s = expira_s
        self.intervalo_min_s = intervalo_min_s
        self.ao_evento = ao_evento
        self.entraram: dict[str, int] = {}
        self.sairam: dict[str, int] = {}
        self._trilhas: list[_Trilha] = []
        self._alertado = False

    def dentro(self, rotulo: Optional[str] = None) -> int:
        if rotulo is not None:
            return max(0, self.entraram.get(rotulo, 0) - self.sairam.get(rotulo, 0))
        return sum(self.dentro(r) for r in set(self.entraram) | set(self.sairam))

    def _emitir(self, evento: Evento, eventos: list[Evento]) -> None:
        eventos.append(evento)
        if self.ao_evento:
            self.ao_evento(evento)

    def atualizar(
        self, deteccoes: Iterable[Deteccao], agora: Optional[float] = None
    ) -> list[Evento]:
        agora = time.monotonic() if agora is None else agora
        eventos: list[Evento] = []
        self._trilhas = [t for t in self._trilhas if agora - t.vista_em <= self.expira_s]
        livres = list(self._trilhas)

        for det in deteccoes:
            candidata, melhor = None, self.distancia_max
            for trilha in livres:
                if trilha.rotulo != det.rotulo:
                    continue
                dist = math.dist(trilha.centro, det.centro)
                if dist < melhor:
                    candidata, melhor = trilha, dist
            if candidata is None:
                self._trilhas.append(_Trilha(det.rotulo, det.centro, agora))
                continue
            livres.remove(candidata)
            anterior, candidata.centro, candidata.vista_em = (
                candidata.centro, det.centro, agora)
            if agora - candidata.cruzou_em < self.intervalo_min_s:
                continue
            if not _intersectam(anterior, det.centro, *self.linha):
                continue
            (x1, y1), (x2, y2) = self.linha
            normal = (-(y2 - y1), x2 - x1)
            movimento = (det.centro[0] - anterior[0], det.centro[1] - anterior[1])
            entrou = (movimento[0] * normal[0] + movimento[1] * normal[1]) > 0
            if self.inverter:
                entrou = not entrou
            candidata.cruzou_em = agora
            if entrou:
                self.entraram[det.rotulo] = self.entraram.get(det.rotulo, 0) + 1
                tipo = "entrou"
            else:
                self.sairam[det.rotulo] = self.sairam.get(det.rotulo, 0) + 1
                tipo = "saiu"
            self._emitir(Evento(tipo, det.rotulo, self.dentro(), agora), eventos)

        if self.dentro() > self.limite and not self._alertado:
            self._alertado = True
            self._emitir(Evento("limite", "total", self.dentro(), agora), eventos)
        elif self.dentro() <= self.limite:
            self._alertado = False
        return eventos


class MonitorRuido:
    """Sensor de ruido opcional: mede dB, nao grava som."""

    def __init__(self, limite_db: float = 85.0, sustentado_s: float = 30.0,
                 intervalo_alerta_s: float = 900.0) -> None:
        self.limite_db = limite_db
        self.sustentado_s = sustentado_s
        self.intervalo_alerta_s = intervalo_alerta_s
        self._desde: Optional[float] = None
        self._ultimo_alerta = -1e9

    def atualizar(self, db: float, agora: Optional[float] = None) -> bool:
        """True quando deve alertar (barulho alto sustentado)."""
        agora = time.monotonic() if agora is None else agora
        if db < self.limite_db:
            self._desde = None
            return False
        if self._desde is None:
            self._desde = agora
        if agora - self._desde < self.sustentado_s:
            return False
        if agora - self._ultimo_alerta < self.intervalo_alerta_s:
            return False
        self._ultimo_alerta = agora
        return True
