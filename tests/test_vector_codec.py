"""
test_vector_codec.py
-----------------------
Testes unitários para gerar_vetor / parse_vetor e validações
associadas (ângulo, velocidade, ordem, modo).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest

from config import MOTOR_IDS, MOTOR_PIN_MAP
from models import ExecutionMode, MotorState, Posture
from vector_codec import (
    AnguloInvalidoError,
    OrdemInvalidaError,
    VelocidadeInvalidaError,
    VetorInvalidoError,
    gerar_vetor,
    parse_vetor,
    validar_angulo,
    validar_ordem,
    validar_velocidade,
)


def _postura_exemplo() -> Posture:
    angulos = [30, 60, 90, 45, 120, 20]
    velocidades = [5, 8, 10, 6, 7, 4]
    motores = {
        motor_id: MotorState(
            motor_id=motor_id,
            nome=motor_id,
            pino=MOTOR_PIN_MAP[motor_id],
            angulo=angulo,
            velocidade=velocidade,
        )
        for motor_id, angulo, velocidade in zip(MOTOR_IDS, angulos, velocidades)
    }
    return Posture(
        nome="Ex1",
        motores=motores,
        ordem=[1, 2, 3, 4, 5, 6],
        modo=ExecutionMode.SEQUENCIAL,
    )


def test_gerar_vetor_formato_esperado():
    vetor = gerar_vetor(_postura_exemplo())
    esperado = (
        "Ex1_M1_30_V1_5_M2_60_V2_8_M3_90_V3_10_M4_45_V4_6_M5_120_V5_7_"
        "M6_20_V6_4_ORDEM_1-2-3-4-5-6_MODO_SEQUENCIAL"
    )
    assert vetor == esperado


def test_parse_vetor_roundtrip():
    postura_original = _postura_exemplo()
    vetor = gerar_vetor(postura_original)
    postura_reconstruida = parse_vetor(vetor)

    assert postura_reconstruida.nome == postura_original.nome
    assert postura_reconstruida.ordem == postura_original.ordem
    assert postura_reconstruida.modo == postura_original.modo
    for motor_id in MOTOR_IDS:
        assert postura_reconstruida.motores[motor_id].angulo == postura_original.motores[motor_id].angulo
        assert postura_reconstruida.motores[motor_id].velocidade == postura_original.motores[motor_id].velocidade


def test_parse_vetor_simultaneo():
    postura = _postura_exemplo()
    postura.modo = ExecutionMode.SIMULTANEO
    postura.ordem = [3, 1, 2, 6, 5, 4]
    vetor = gerar_vetor(postura)
    reconstruida = parse_vetor(vetor)
    assert reconstruida.modo == ExecutionMode.SIMULTANEO
    assert reconstruida.ordem == [3, 1, 2, 6, 5, 4]


def test_parse_vetor_mal_formatado_levanta_erro():
    with pytest.raises(VetorInvalidoError):
        parse_vetor("isso_nao_e_um_vetor_valido")


def test_validar_angulo_fora_do_intervalo():
    with pytest.raises(AnguloInvalidoError):
        validar_angulo(200)
    with pytest.raises(AnguloInvalidoError):
        validar_angulo(-1)
    validar_angulo(0)
    validar_angulo(180)


def test_validar_velocidade_fora_do_intervalo():
    with pytest.raises(VelocidadeInvalidaError):
        validar_velocidade(0)
    with pytest.raises(VelocidadeInvalidaError):
        validar_velocidade(11)
    validar_velocidade(1)
    validar_velocidade(10)


@pytest.mark.parametrize(
    "ordem_texto",
    [
        "1-2-3-4-5-7",     # número fora do intervalo
        "1-2-3-4-5-5",     # número repetido
        "1-2-3-4-5",       # faltando um número
        "1;2;3;4;5;6",     # separador inválido
        "",
    ],
)
def test_validar_ordem_invalida(ordem_texto):
    with pytest.raises(OrdemInvalidaError):
        validar_ordem(ordem_texto)


def test_validar_ordem_valida():
    assert validar_ordem("1-2-3-4-5-6") == [1, 2, 3, 4, 5, 6]
    assert validar_ordem("3-1-2-6-5-4") == [3, 1, 2, 6, 5, 4]
