"""
simulation_engine.py
----------------------
Motor de simulação: mantém o estado (ângulo atual) de cada servo
virtual e executa posturas usando o MotionEngine, sem depender de
hardware. É usado tanto pela Aba 1 (visualização em tempo real dos
sliders) quanto pela Aba 2 (execução de posturas salvas em modo
simulação).

Conceito de Sistemas Digitais: simular o atuador antes de acionar o
hardware real é uma prática comum em desenvolvimento embarcado -
permite validar a lógica de controle sem risco de dano físico.
"""

from __future__ import annotations

import threading
from typing import Callable

from config import ANGLE_DEFAULT, MOTOR_IDS
from models import Posture
from motion_engine import MotionEngine


# Assinatura do callback de atualização visual: (motor_id, angulo) -> None
AtualizarVisualFn = Callable[[str, int], None]


class SimulationEngine:
    """Gerencia o estado dos servos virtuais e sua execução."""

    def __init__(self) -> None:
        self._angulos: dict[str, int] = {motor_id: ANGLE_DEFAULT for motor_id in MOTOR_IDS}
        self._lock = threading.Lock()
        self._callbacks_visuais: list[AtualizarVisualFn] = []
        self._motion_engine = MotionEngine(
            aplicar_angulo=self._aplicar_angulo,
            obter_angulo_atual=self.obter_angulo,
        )
        self._thread_execucao: threading.Thread | None = None

    def registrar_callback_visual(self, callback: AtualizarVisualFn) -> None:
        """Registra uma função chamada a cada atualização de ângulo (ex.: sinal Qt).

        Múltiplas telas (abas) podem se inscrever simultaneamente.
        """
        self._callbacks_visuais.append(callback)

    def obter_angulo(self, motor_id: str) -> int:
        with self._lock:
            return self._angulos.get(motor_id, ANGLE_DEFAULT)

    def definir_angulo_manual(self, motor_id: str, angulo: int) -> None:
        """Usado pela Aba 1 quando o usuário move um slider manualmente."""
        self._aplicar_angulo(motor_id, angulo)

    def _aplicar_angulo(self, motor_id: str, angulo: int) -> None:
        with self._lock:
            self._angulos[motor_id] = angulo
        for callback in self._callbacks_visuais:
            callback(motor_id, angulo)

    def simular_movimento(self, postura: Posture, bloqueante: bool = False) -> None:
        """
        Executa a postura no simulador (interpolação suave, respeitando
        ordem/velocidade/modo). Por padrão roda em thread separada para
        não travar a interface gráfica.
        """
        if self.esta_executando():
            self.parar()
            if self._thread_execucao:
                self._thread_execucao.join(timeout=1.0)

        if bloqueante:
            self._motion_engine.executar_posicoes(postura)
            return

        self._thread_execucao = threading.Thread(
            target=self._motion_engine.executar_posicoes,
            args=(postura,),
            daemon=True,
        )
        self._thread_execucao.start()

    def esta_executando(self) -> bool:
        return bool(self._thread_execucao and self._thread_execucao.is_alive())

    def parar(self) -> None:
        self._motion_engine.parar()

    def resetar(self) -> None:
        """Retorna todos os servos virtuais para 0 graus."""
        for motor_id in MOTOR_IDS:
            self._aplicar_angulo(motor_id, ANGLE_DEFAULT)
