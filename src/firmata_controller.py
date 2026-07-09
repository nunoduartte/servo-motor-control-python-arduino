"""
firmata_controller.py
------------------------
Controlador responsável pela comunicação com o Arduino Uno real via
protocolo Firmata (biblioteca pyfirmata2), usando o firmware
StandardFirmata (ver arduino/README.md).

Conceito de Sistemas Digitais: Firmata é um protocolo serial que
permite ao host (Python) comandar periféricos do microcontrolador sem
precisar reprogramar o firmware a cada mudança de lógica - o Arduino
apenas "obedece" comandos genéricos (configurar pino como servo,
escrever ângulo, etc.), enquanto toda a lógica de controle vive no
host.
"""

from __future__ import annotations

import threading

from config import MOTOR_PIN_MAP
from models import Posture
from motion_engine import MotionEngine


class ArduinoNaoConectadoError(Exception):
    """Levantado ao tentar operar o Arduino sem conexão ativa."""


class PortaSerialInvalidaError(Exception):
    """Levantado quando a porta serial informada não pode ser aberta."""


class FirmataController:
    """Encapsula a conexão Firmata e o envio de ângulos para os servos."""

    def __init__(self) -> None:
        self._board = None
        self._pinos_servo: dict[str, object] = {}
        self._angulos_atuais: dict[str, int] = {motor_id: 0 for motor_id in MOTOR_PIN_MAP}
        self._lock = threading.Lock()
        self._motion_engine = MotionEngine(
            aplicar_angulo=self._aplicar_angulo,
            obter_angulo_atual=self.obter_angulo,
        )
        self._thread_execucao: threading.Thread | None = None
        self._on_atualizar = None  # callback opcional (motor_id, angulo) -> None

    # ------------------------------------------------------------------
    # Conexão
    # ------------------------------------------------------------------
    def conectar(self, porta: str) -> None:
        """
        Abre a conexão serial com o Arduino via Firmata e configura os
        pinos 3, 5, 6, 9, 10 e 11 como pinos de servo.
        """
        if not porta or not porta.strip():
            raise PortaSerialInvalidaError("Informe uma porta serial válida (ex.: /dev/ttyACM0, COM3).")

        try:
            from pyfirmata2 import Arduino
        except ImportError as exc:
            raise RuntimeError(
                "A biblioteca 'pyfirmata2' não está instalada. Rode: pip install -r requirements.txt"
            ) from exc

        try:
            self._board = Arduino(porta.strip())
        except Exception as exc:  # a lib levanta exceções genéricas de serial
            self._board = None
            raise PortaSerialInvalidaError(
                f"Não foi possível conectar na porta '{porta}'. Verifique se o Arduino está "
                f"conectado, se a porta está correta e se nenhum outro programa (ex.: "
                f"Arduino IDE / Serial Monitor) está usando a porta. Detalhe: {exc}"
            ) from exc

        try:
            for motor_id, pino in MOTOR_PIN_MAP.items():
                self._pinos_servo[motor_id] = self._board.get_pin(f"d:{pino}:s")
        except Exception as exc:
            self.desconectar()
            raise RuntimeError(f"Falha ao configurar pinos de servo: {exc}") from exc

        # Garante que todos os servos comecem em 0 graus (Requisito 2)
        for motor_id in MOTOR_PIN_MAP:
            self._aplicar_angulo(motor_id, 0)

    def desconectar(self) -> None:
        """Encerra a conexão serial com o Arduino, se houver."""
        self.parar()
        if self._board is not None:
            try:
                self._board.exit()
            except Exception:
                pass
        self._board = None
        self._pinos_servo.clear()

    def esta_conectado(self) -> bool:
        return self._board is not None

    # ------------------------------------------------------------------
    # Callback visual (opcional, para refletir na UI o que foi enviado)
    # ------------------------------------------------------------------
    def registrar_callback_visual(self, callback) -> None:
        self._on_atualizar = callback

    def obter_angulo(self, motor_id: str) -> int:
        with self._lock:
            return self._angulos_atuais.get(motor_id, 0)

    # ------------------------------------------------------------------
    # Envio de ângulos
    # ------------------------------------------------------------------
    def enviar_para_arduino(self, motor_id: str, angulo: int) -> None:
        """Envia um único ângulo (0-180) diretamente para o pino do servo."""
        self._aplicar_angulo(motor_id, angulo)

    def _aplicar_angulo(self, motor_id: str, angulo: int) -> None:
        if not self.esta_conectado():
            raise ArduinoNaoConectadoError(
                "Arduino não está conectado. Conecte-se antes de executar uma postura."
            )
        pino = self._pinos_servo.get(motor_id)
        if pino is None:
            raise RuntimeError(f"Pino de servo não configurado para {motor_id}.")

        pino.write(angulo)
        with self._lock:
            self._angulos_atuais[motor_id] = angulo
        if self._on_atualizar:
            self._on_atualizar(motor_id, angulo)

    # ------------------------------------------------------------------
    # Execução de posturas (com interpolação suave via MotionEngine)
    # ------------------------------------------------------------------
    def executar_posicoes(self, postura: Posture, bloqueante: bool = False) -> None:
        if not self.esta_conectado():
            raise ArduinoNaoConectadoError(
                "Arduino não está conectado. Conecte-se antes de executar uma postura."
            )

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
