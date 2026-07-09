"""
posture_repository.py
----------------------
Responsável por persistir e carregar posturas na pasta `logs/`.

Cada postura gera dois arquivos:
    logs/<nome>.txt   -> vetor de controle (formato obrigatório)
    logs/<nome>.json  -> metadados auxiliares (formato de apoio)

Conceito de Sistemas Digitais: aqui tratamos o "log" como memória não
volátil - o estado de uma configuração de atuadores persiste em disco
e pode ser recarregado e reexecutado a qualquer momento.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict
from pathlib import Path

from config import LOGS_DIR
from models import ExecutionMode, MotorState, Posture
from vector_codec import VetorInvalidoError, gerar_vetor, parse_vetor


class PosturaNaoEncontradaError(Exception):
    """Levantado quando o arquivo de uma postura não existe."""


class PastaDeLogsInexistenteError(Exception):
    """Levantado quando a pasta de logs não existe e não pode ser criada."""


_NOME_SEGURO_REGEX = re.compile(r"[^A-Za-z0-9_\-]+")


def _sanitizar_nome(nome: str) -> str:
    """Converte o nome da postura em um nome de arquivo seguro."""
    nome_limpo = nome.strip().replace(" ", "_")
    nome_limpo = _NOME_SEGURO_REGEX.sub("", nome_limpo)
    if not nome_limpo:
        raise ValueError("Nome de postura inválido/vazio após sanitização.")
    return nome_limpo


def _garantir_pasta_logs() -> Path:
    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise PastaDeLogsInexistenteError(
            f"Não foi possível criar/acessar a pasta de logs: {LOGS_DIR}"
        ) from exc
    return LOGS_DIR


def salvar_postura(postura: Posture) -> Path:
    """
    Salva uma postura como .txt (vetor obrigatório) + .json (auxiliar).
    Retorna o caminho do arquivo .txt gerado.
    """
    pasta = _garantir_pasta_logs()
    nome_arquivo = _sanitizar_nome(postura.nome)

    vetor_texto = gerar_vetor(postura)

    caminho_txt = pasta / f"{nome_arquivo}.txt"
    caminho_txt.write_text(vetor_texto, encoding="utf-8")

    caminho_json = pasta / f"{nome_arquivo}.json"
    dados_json = {
        "nome": postura.nome,
        "vetor": vetor_texto,
        "modo": postura.modo.value,
        "ordem": postura.ordem,
        "motores": {
            motor_id: {
                "nome": motor.nome,
                "pino": motor.pino,
                "angulo": motor.angulo,
                "velocidade": motor.velocidade,
            }
            for motor_id, motor in postura.motores.items()
        },
        "criado_em": postura.criado_em.isoformat(),
    }
    caminho_json.write_text(
        json.dumps(dados_json, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    return caminho_txt


def listar_posturas() -> list[str]:
    """Retorna os nomes (sem extensão) de todas as posturas salvas em logs/."""
    pasta = _garantir_pasta_logs()
    nomes = sorted(p.stem for p in pasta.glob("*.txt"))
    return nomes


def carregar_posicoes(nome_arquivo: str) -> Posture:
    """
    Carrega uma postura pelo nome do arquivo (sem extensão) a partir da
    pasta logs/, fazendo parsing do vetor de controle salvo em .txt.
    """
    pasta = _garantir_pasta_logs()
    caminho_txt = pasta / f"{nome_arquivo}.txt"

    if not caminho_txt.exists():
        raise PosturaNaoEncontradaError(
            f"Postura '{nome_arquivo}' não encontrada em {pasta}."
        )

    texto = caminho_txt.read_text(encoding="utf-8").strip()
    try:
        postura = parse_vetor(texto)
    except VetorInvalidoError as exc:
        raise VetorInvalidoError(
            f"Arquivo '{caminho_txt.name}' contém um vetor mal formatado: {exc}"
        ) from exc

    # Preferimos os nomes amigáveis de motor guardados no JSON auxiliar,
    # se existir, pois o .txt não guarda o "nome" individual do motor.
    caminho_json = pasta / f"{nome_arquivo}.json"
    if caminho_json.exists():
        try:
            dados = json.loads(caminho_json.read_text(encoding="utf-8"))
            for motor_id, info in dados.get("motores", {}).items():
                if motor_id in postura.motores:
                    postura.motores[motor_id].nome = info.get(
                        "nome", postura.motores[motor_id].nome
                    )
        except (json.JSONDecodeError, OSError):
            pass  # JSON auxiliar corrompido não deve impedir o carregamento

    return postura
