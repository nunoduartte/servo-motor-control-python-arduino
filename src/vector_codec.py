"""
vector_codec.py
----------------
Codificação e decodificação do "vetor de controle" textual - o formato
didático usado para representar uma postura como uma única string,
por exemplo:

    Ex1_M1_30_V1_5_M2_60_V2_8_M3_90_V3_10_M4_45_V4_6_M5_120_V5_7_
    M6_20_V6_4_ORDEM_1-2-3-4-5-6_MODO_SEQUENCIAL

Conceito de Sistemas Digitais: representar um estado de múltiplos
atuadores como um vetor serializado é análogo a um "frame" de
controle enviado em um barramento - cada campo tem posição e
significado fixos.

Este módulo expõe:
    gerar_vetor(postura)  -> str
    parse_vetor(texto)    -> Postura
mais funções de validação usadas pela UI e pelo repositório.
"""

from __future__ import annotations

import re

from config import ANGLE_MAX, ANGLE_MIN, MOTOR_IDS, MOTOR_PIN_MAP, SPEED_MAX, SPEED_MIN
from models import ExecutionMode, MotorState, Posture


class VetorInvalidoError(Exception):
    """Levantado quando um vetor de controle está mal formatado."""


class AnguloInvalidoError(Exception):
    """Levantado quando um ângulo está fora do intervalo permitido."""


class VelocidadeInvalidaError(Exception):
    """Levantado quando uma velocidade está fora do intervalo permitido."""


class OrdemInvalidaError(Exception):
    """Levantado quando a ordem de execução é mal formatada."""


# ---------------------------------------------------------------------------
# Validações (Requisito 10)
# ---------------------------------------------------------------------------
def validar_angulo(angulo: int) -> None:
    if not (ANGLE_MIN <= angulo <= ANGLE_MAX):
        raise AnguloInvalidoError(
            f"Ângulo {angulo} fora do intervalo permitido "
            f"[{ANGLE_MIN}, {ANGLE_MAX}]."
        )


def validar_velocidade(velocidade: int) -> None:
    if not (SPEED_MIN <= velocidade <= SPEED_MAX):
        raise VelocidadeInvalidaError(
            f"Velocidade {velocidade} fora do intervalo permitido "
            f"[{SPEED_MIN}, {SPEED_MAX}]."
        )


def validar_ordem(ordem_texto: str) -> list[int]:
    """
    Valida uma string de ordem no formato "1-2-3-4-5-6" e retorna a
    lista de inteiros correspondente.

    Regras: deve conter exatamente os números 1..6, sem repetição, sem
    valores fora do intervalo e sem caracteres inesperados.
    """
    if not re.fullmatch(r"\d+(-\d+)*", ordem_texto or ""):
        raise OrdemInvalidaError(
            f"Ordem '{ordem_texto}' mal formatada. Use o formato 1-2-3-4-5-6."
        )

    numeros = [int(parte) for parte in ordem_texto.split("-")]

    esperado = set(range(1, len(MOTOR_IDS) + 1))
    if set(numeros) != esperado or len(numeros) != len(esperado):
        raise OrdemInvalidaError(
            f"Ordem '{ordem_texto}' deve conter cada número de 1 a "
            f"{len(MOTOR_IDS)} exatamente uma vez."
        )

    return numeros


def validar_modo(modo_texto: str) -> ExecutionMode:
    try:
        return ExecutionMode(modo_texto.strip().upper())
    except ValueError as exc:
        raise VetorInvalidoError(
            f"Modo '{modo_texto}' inválido. Use SEQUENCIAL ou SIMULTANEO."
        ) from exc


# ---------------------------------------------------------------------------
# gerar_vetor / parse_vetor
# ---------------------------------------------------------------------------
def gerar_vetor(postura: Posture) -> str:
    """
    Gera a string do vetor de controle a partir de uma Postura, no
    formato:
        <nome>_M1_<ang>_V1_<vel>_M2_<ang>_V2_<vel>_..._
        ORDEM_<n-n-n-n-n-n>_MODO_<SEQUENCIAL|SIMULTANEO>
    """
    partes = [postura.nome]

    for indice, motor_id in enumerate(MOTOR_IDS, start=1):
        motor = postura.motores.get(motor_id)
        if motor is None:
            raise VetorInvalidoError(f"Motor {motor_id} ausente na postura.")

        validar_angulo(motor.angulo)
        validar_velocidade(motor.velocidade)

        partes.append(f"M{indice}")
        partes.append(str(motor.angulo))
        partes.append(f"V{indice}")
        partes.append(str(motor.velocidade))

    ordem_texto = "-".join(str(n) for n in postura.ordem)
    validar_ordem(ordem_texto)

    partes.append("ORDEM")
    partes.append(ordem_texto)
    partes.append("MODO")
    partes.append(postura.modo.value)

    return "_".join(partes)


_VETOR_REGEX = re.compile(
    r"^(?P<nome>.+?)"
    r"(?:_M(?P<i1>\d)_(?P<a1>\d+)_V\d_(?P<v1>\d+))"
    r"(?:_M(?P<i2>\d)_(?P<a2>\d+)_V\d_(?P<v2>\d+))"
    r"(?:_M(?P<i3>\d)_(?P<a3>\d+)_V\d_(?P<v3>\d+))"
    r"(?:_M(?P<i4>\d)_(?P<a4>\d+)_V\d_(?P<v4>\d+))"
    r"(?:_M(?P<i5>\d)_(?P<a5>\d+)_V\d_(?P<v5>\d+))"
    r"(?:_M(?P<i6>\d)_(?P<a6>\d+)_V\d_(?P<v6>\d+))"
    r"_ORDEM_(?P<ordem>[\d-]+)"
    r"_MODO_(?P<modo>SEQUENCIAL|SIMULTANEO)$"
)


def parse_vetor(texto: str) -> Posture:
    """
    Faz o parsing de uma string de vetor de controle e devolve um
    objeto Posture totalmente populado. Levanta VetorInvalidoError (ou
    uma das exceções de validação específicas) se o texto não seguir o
    formato esperado.
    """
    texto = (texto or "").strip()
    match = _VETOR_REGEX.match(texto)
    if not match:
        raise VetorInvalidoError(
            "Vetor mal formatado. Esperado algo como: "
            "Nome_M1_30_V1_5_..._M6_20_V6_4_ORDEM_1-2-3-4-5-6_MODO_SEQUENCIAL"
        )

    grupos = match.groupdict()

    motores: dict[str, MotorState] = {}
    for indice_texto, motor_id in zip("123456", MOTOR_IDS):
        angulo = int(grupos[f"a{indice_texto}"])
        velocidade = int(grupos[f"v{indice_texto}"])
        validar_angulo(angulo)
        validar_velocidade(velocidade)
        motores[motor_id] = MotorState(
            motor_id=motor_id,
            nome=motor_id,
            pino=MOTOR_PIN_MAP[motor_id],
            angulo=angulo,
            velocidade=velocidade,
        )

    ordem = validar_ordem(grupos["ordem"])
    modo = validar_modo(grupos["modo"])

    return Posture(
        nome=grupos["nome"],
        motores=motores,
        ordem=ordem,
        modo=modo,
    )
