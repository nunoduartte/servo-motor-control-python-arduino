"""
models.py
---------
Modelagem de dados do projeto usando dataclasses.

Conceito de Sistemas Digitais: uma "postura" representa um vetor de
controle - um conjunto de valores (ângulo, velocidade) aplicados
simultaneamente a múltiplos atuadores, mais a informação de ordem e
modo de execução (sequencial x simultâneo).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from config import ANGLE_DEFAULT, MOTOR_IDS, SPEED_DEFAULT


class ExecutionMode(str, Enum):
    """Modo de execução dos motores de uma postura."""

    SEQUENCIAL = "SEQUENCIAL"
    SIMULTANEO = "SIMULTANEO"


@dataclass
class MotorState:
    """Estado individual de um servomotor (canal lógico M1..M6)."""

    motor_id: str          # "M1".."M6" (chave fixa usada no vetor)
    nome: str               # nome amigável definido pelo usuário
    pino: int                # pino físico no Arduino
    angulo: int = ANGLE_DEFAULT
    velocidade: int = SPEED_DEFAULT

    def copia(self) -> "MotorState":
        return MotorState(
            motor_id=self.motor_id,
            nome=self.nome,
            pino=self.pino,
            angulo=self.angulo,
            velocidade=self.velocidade,
        )


@dataclass
class Posture:
    """
    Representa uma postura completa: o vetor de controle dos 6 motores
    mais os metadados de execução (ordem e modo).
    """

    nome: str
    motores: dict[str, MotorState] = field(default_factory=dict)
    ordem: list[int] = field(default_factory=lambda: [1, 2, 3, 4, 5, 6])
    modo: ExecutionMode = ExecutionMode.SEQUENCIAL
    criado_em: datetime = field(default_factory=datetime.now)

    def motor_por_indice(self, indice: int) -> MotorState:
        """Retorna o MotorState correspondente ao índice 1..6 da ordem."""
        motor_id = f"M{indice}"
        return self.motores[motor_id]
