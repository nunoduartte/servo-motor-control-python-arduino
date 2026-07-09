"""
motion_engine.py
------------------
Motor de movimento genérico: calcula a interpolação (passos
intermediários) necessária para levar cada servo do ângulo atual até o
ângulo alvo, respeitando velocidade individual, ordem de execução e
modo (SEQUENCIAL ou SIMULTANEO).

Este módulo é agnóstico de "destino" - ele apenas chama um callback
`aplicar_angulo(motor_id, angulo)` a cada passo. Tanto o modo
simulação (simulation_engine.py) quanto o modo Arduino real
(firmata_controller.py) reutilizam este motor, passando callbacks
diferentes.

Conceito de Sistemas Digitais: a interpolação por passos é uma forma
simples de "rampa" de controle - evita mudanças bruscas de posição do
atuador, semelhante a uma variação suave de duty-cycle em PWM.
"""

from __future__ import annotations

import threading
import time
from typing import Callable, Iterable

from config import (
    BASE_STEP_DELAY_SEC,
    INTERPOLATION_STEP_DEG,
    MIN_STEP_DELAY_SEC,
    SPEED_MAX,
    SPEED_MIN,
)
from models import ExecutionMode, Posture

# Assinatura do callback chamado a cada passo de movimento.
AplicarAnguloFn = Callable[[str, int], None]
ObterAnguloAtualFn = Callable[[str], int]


def delay_para_velocidade(velocidade: int) -> float:
    """
    Converte a velocidade didática (1..10) em um atraso, em segundos,
    entre passos de interpolação. Velocidade maior -> atraso menor.
    """
    velocidade = max(SPEED_MIN, min(SPEED_MAX, velocidade))
    fator = (velocidade - SPEED_MIN) / (SPEED_MAX - SPEED_MIN)  # 0..1
    delay = BASE_STEP_DELAY_SEC * (1 - fator) + MIN_STEP_DELAY_SEC * fator
    return max(MIN_STEP_DELAY_SEC, delay)


def gerar_passos(angulo_inicial: int, angulo_final: int, passo: int = INTERPOLATION_STEP_DEG) -> list[int]:
    """Gera a lista de ângulos intermediários entre o início e o fim (inclusive)."""
    if angulo_inicial == angulo_final:
        return [angulo_final]

    direcao = 1 if angulo_final > angulo_inicial else -1
    valores = list(range(angulo_inicial, angulo_final, direcao * passo))
    valores.append(angulo_final)
    # remove o próprio ponto inicial da lista de passos futuros
    return valores[1:] if valores and valores[0] == angulo_inicial else valores


class MotionEngine:
    """Executa posturas (vetores de controle) com movimento suave."""

    def __init__(
        self,
        aplicar_angulo: AplicarAnguloFn,
        obter_angulo_atual: ObterAnguloAtualFn,
    ) -> None:
        self._aplicar_angulo = aplicar_angulo
        self._obter_angulo_atual = obter_angulo_atual
        self._parar_evento = threading.Event()

    def parar(self) -> None:
        """Sinaliza para interromper a execução em andamento."""
        self._parar_evento.set()

    def executar_posicoes(self, postura: Posture) -> None:
        """
        Executa a postura (bloqueante - deve ser chamado em thread
        separada da UI). Respeita ordem, velocidade individual de cada
        motor e o modo SEQUENCIAL/SIMULTANEO.
        """
        self._parar_evento.clear()

        if postura.modo == ExecutionMode.SEQUENCIAL:
            self._executar_sequencial(postura)
        else:
            self._executar_simultaneo(postura)

    # ------------------------------------------------------------------
    def _executar_sequencial(self, postura: Posture) -> None:
        for indice in postura.ordem:
            if self._parar_evento.is_set():
                return
            motor = postura.motor_por_indice(indice)
            self._mover_motor(motor.motor_id, motor.angulo, motor.velocidade)

    def _executar_simultaneo(self, postura: Posture) -> None:
        # Monta, para cada motor (na ordem definida), a fila de passos e
        # o atraso entre eles; depois intercala a execução (round robin)
        # respeitando o tempo individual de cada motor.
        tarefas = []
        for indice in postura.ordem:
            motor = postura.motor_por_indice(indice)
            angulo_atual = self._obter_angulo_atual(motor.motor_id)
            passos = gerar_passos(angulo_atual, motor.angulo)
            delay = delay_para_velocidade(motor.velocidade)
            tarefas.append(
                {
                    "motor_id": motor.motor_id,
                    "passos": passos,
                    "delay": delay,
                    "proxima_execucao": time.monotonic(),
                    "indice_passo": 0,
                }
            )

        pendentes = [t for t in tarefas if t["passos"]]
        while pendentes:
            if self._parar_evento.is_set():
                return
            agora = time.monotonic()
            ainda_pendentes = []
            proxima_espera = None

            for tarefa in pendentes:
                if agora >= tarefa["proxima_execucao"]:
                    angulo = tarefa["passos"][tarefa["indice_passo"]]
                    self._aplicar_angulo(tarefa["motor_id"], angulo)
                    tarefa["indice_passo"] += 1
                    tarefa["proxima_execucao"] = agora + tarefa["delay"]

                if tarefa["indice_passo"] < len(tarefa["passos"]):
                    ainda_pendentes.append(tarefa)
                    espera = tarefa["proxima_execucao"] - agora
                    if proxima_espera is None or espera < proxima_espera:
                        proxima_espera = espera

            pendentes = ainda_pendentes
            if pendentes and proxima_espera and proxima_espera > 0:
                time.sleep(min(proxima_espera, MIN_STEP_DELAY_SEC * 2))

    def _mover_motor(self, motor_id: str, angulo_alvo: int, velocidade: int) -> None:
        angulo_atual = self._obter_angulo_atual(motor_id)
        delay = delay_para_velocidade(velocidade)
        for angulo in gerar_passos(angulo_atual, angulo_alvo):
            if self._parar_evento.is_set():
                return
            self._aplicar_angulo(motor_id, angulo)
            time.sleep(delay)
