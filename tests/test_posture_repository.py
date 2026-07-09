"""
test_posture_repository.py
------------------------------
Testes unitários para salvar_postura / carregar_posicoes / listar_posturas,
usando uma pasta de logs temporária (isolada dos logs reais do projeto).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest

import config
import posture_repository as repo
from models import ExecutionMode, MotorState, Posture
from config import MOTOR_IDS, MOTOR_PIN_MAP


@pytest.fixture(autouse=True)
def pasta_logs_temporaria(tmp_path, monkeypatch):
    """Redireciona LOGS_DIR para uma pasta temporária durante os testes."""
    monkeypatch.setattr(config, "LOGS_DIR", tmp_path)
    monkeypatch.setattr(repo, "LOGS_DIR", tmp_path)
    yield tmp_path


def _postura_exemplo(nome: str = "TestePostura") -> Posture:
    motores = {
        motor_id: MotorState(
            motor_id=motor_id,
            nome=f"Motor {motor_id}",
            pino=MOTOR_PIN_MAP[motor_id],
            angulo=45,
            velocidade=5,
        )
        for motor_id in MOTOR_IDS
    }
    return Posture(nome=nome, motores=motores, ordem=[1, 2, 3, 4, 5, 6], modo=ExecutionMode.SIMULTANEO)


def test_salvar_postura_cria_txt_e_json(pasta_logs_temporaria):
    postura = _postura_exemplo()
    caminho_txt = repo.salvar_postura(postura)

    assert caminho_txt.exists()
    assert caminho_txt.suffix == ".txt"
    assert (pasta_logs_temporaria / "TestePostura.json").exists()


def test_listar_posturas(pasta_logs_temporaria):
    repo.salvar_postura(_postura_exemplo("Postura_A"))
    repo.salvar_postura(_postura_exemplo("Postura_B"))

    nomes = repo.listar_posturas()
    assert nomes == ["Postura_A", "Postura_B"]


def test_carregar_posicoes_recupera_dados_salvos(pasta_logs_temporaria):
    original = _postura_exemplo("PosturaCarregada")
    repo.salvar_postura(original)

    carregada = repo.carregar_posicoes("PosturaCarregada")

    assert carregada.nome == original.nome
    assert carregada.modo == original.modo
    assert carregada.ordem == original.ordem
    for motor_id in MOTOR_IDS:
        assert carregada.motores[motor_id].angulo == original.motores[motor_id].angulo
        assert carregada.motores[motor_id].velocidade == original.motores[motor_id].velocidade
        # nomes amigáveis vêm do .json auxiliar
        assert carregada.motores[motor_id].nome == f"Motor {motor_id}"


def test_carregar_posicoes_arquivo_ausente_levanta_erro(pasta_logs_temporaria):
    with pytest.raises(repo.PosturaNaoEncontradaError):
        repo.carregar_posicoes("NaoExiste")
