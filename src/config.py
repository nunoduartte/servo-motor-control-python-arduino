"""
config.py
---------
Configurações globais do projeto: mapeamento de pinos, limites de
ângulo/velocidade e caminhos de pastas.

Conceito de Sistemas Digitais: aqui definimos o "mapa de hardware" -
a relação entre os canais lógicos (M1..M6) usados na interface e os
pinos físicos do Arduino que geram o sinal PWM para cada servomotor.
"""

from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# Mapeamento dos motores -> pinos digitais do Arduino Uno (compatíveis com PWM)
# ---------------------------------------------------------------------------
MOTOR_PIN_MAP: dict[str, int] = {
    "M1": 3,
    "M2": 5,
    "M3": 6,
    "M4": 9,
    "M5": 10,
    "M6": 11,
}

MOTOR_IDS: list[str] = list(MOTOR_PIN_MAP.keys())  # ["M1", ..., "M6"]

# ---------------------------------------------------------------------------
# Limites de validação (Requisito 10)
# ---------------------------------------------------------------------------
ANGLE_MIN = 0
ANGLE_MAX = 180
ANGLE_DEFAULT = 0

SPEED_MIN = 1   # 1 = mais lento
SPEED_MAX = 10  # 10 = mais rápido
SPEED_DEFAULT = 5

# ---------------------------------------------------------------------------
# Caminhos do projeto
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOGS_DIR = PROJECT_ROOT / "logs"

# ---------------------------------------------------------------------------
# Parâmetros de interpolação / movimento suave
# ---------------------------------------------------------------------------
# Passo angular (graus) aplicado a cada iteração da interpolação.
INTERPOLATION_STEP_DEG = 1

# Tempo base (segundos) entre passos, para velocidade = SPEED_MIN.
# Velocidades maiores reduzem esse intervalo proporcionalmente.
BASE_STEP_DELAY_SEC = 0.05

# Intervalo mínimo entre passos, mesmo na velocidade máxima.
MIN_STEP_DELAY_SEC = 0.005

# Taxa de atualização (segundos) do timer de UI para simulação visual.
UI_TICK_SEC = 0.03
