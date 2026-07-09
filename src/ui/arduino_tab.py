"""
arduino_tab.py
-----------------
Aba 3 - Execução de posturas salvas no Arduino Uno real, via Firmata.

Permite informar a porta serial, conectar/desconectar, visualizar o
status da conexão, listar e selecionar posturas salvas, visualizar o
vetor carregado e executá-lo no hardware real, com tratamento visual
de erros (Arduino não conectado, porta inválida, etc.).
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from firmata_controller import (
    ArduinoNaoConectadoError,
    FirmataController,
    PortaSerialInvalidaError,
)
from models import Posture
from posture_repository import PosturaNaoEncontradaError, carregar_posicoes, listar_posturas
from vector_codec import VetorInvalidoError, gerar_vetor


class _PonteVisual(QObject):
    angulo_atualizado = Signal(str, int)


class ArduinoTab(QWidget):
    """Aba de conexão e execução de posturas no Arduino real."""

    def __init__(self, firmata_controller: FirmataController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._controller = firmata_controller
        self._postura_atual: Posture | None = None

        self._ponte = _PonteVisual()
        self._ponte.angulo_atualizado.connect(self._log_angulo_enviado, Qt.QueuedConnection)
        self._controller.registrar_callback_visual(
            lambda motor_id, angulo: self._ponte.angulo_atualizado.emit(motor_id, angulo)
        )

        layout_principal = QVBoxLayout(self)

        # ------------------------------------------------------------
        # Conexão
        # ------------------------------------------------------------
        grupo_conexao = QGroupBox("Conexão com o Arduino (Firmata)")
        layout_conexao = QHBoxLayout(grupo_conexao)

        layout_conexao.addWidget(QLabel("Porta serial:"))
        self.campo_porta = QLineEdit()
        self.campo_porta.setPlaceholderText("/dev/ttyACM0, /dev/ttyUSB0 ou COM3")
        layout_conexao.addWidget(self.campo_porta, stretch=1)

        self.botao_conectar = QPushButton("Conectar")
        self.botao_conectar.setProperty("variant", "success")
        self.botao_desconectar = QPushButton("Desconectar")
        self.botao_desconectar.setProperty("variant", "danger")
        self.botao_desconectar.setEnabled(False)
        layout_conexao.addWidget(self.botao_conectar)
        layout_conexao.addWidget(self.botao_desconectar)

        layout_principal.addWidget(grupo_conexao)

        self.label_status_conexao = QLabel("● Desconectado")
        self.label_status_conexao.setProperty("role", "status-error")
        layout_principal.addWidget(self.label_status_conexao)

        # ------------------------------------------------------------
        # Posturas
        # ------------------------------------------------------------
        linha_posturas = QHBoxLayout()

        grupo_lista = QGroupBox("Posturas salvas (logs/)")
        layout_lista = QVBoxLayout(grupo_lista)
        self.lista_posturas = QListWidget()
        self.lista_posturas.currentTextChanged.connect(self._selecionar_postura)
        layout_lista.addWidget(self.lista_posturas)
        self.botao_atualizar_lista = QPushButton("Atualizar lista")
        self.botao_atualizar_lista.setProperty("variant", "secondary")
        self.botao_atualizar_lista.clicked.connect(self.carregar_posicoes)
        layout_lista.addWidget(self.botao_atualizar_lista)
        linha_posturas.addWidget(grupo_lista, stretch=1)

        grupo_vetor = QGroupBox("Vetor de controle carregado")
        layout_vetor = QVBoxLayout(grupo_vetor)
        self.texto_vetor = QTextEdit()
        self.texto_vetor.setProperty("role", "preview")
        self.texto_vetor.setReadOnly(True)
        self.texto_vetor.setPlaceholderText("Selecione uma postura na lista para visualizar o vetor.")
        layout_vetor.addWidget(self.texto_vetor)
        linha_posturas.addWidget(grupo_vetor, stretch=1)

        layout_principal.addLayout(linha_posturas, stretch=1)

        linha_execucao = QHBoxLayout()
        self.botao_executar = QPushButton("Executar postura no Arduino")
        self.botao_executar.setProperty("variant", "success")
        self.botao_parar = QPushButton("Parar execução")
        self.botao_parar.setProperty("variant", "danger")
        linha_execucao.addWidget(self.botao_executar)
        linha_execucao.addWidget(self.botao_parar)
        layout_principal.addLayout(linha_execucao)

        self.texto_log = QTextEdit()
        self.texto_log.setProperty("role", "preview")
        self.texto_log.setReadOnly(True)
        self.texto_log.setMaximumHeight(110)
        self.texto_log.setPlaceholderText("Log de eventos aparecerá aqui...")
        layout_principal.addWidget(self.texto_log)

        # Conexões
        self.botao_conectar.clicked.connect(self._conectar)
        self.botao_desconectar.clicked.connect(self._desconectar)
        self.botao_executar.clicked.connect(self.executar_posicoes)
        self.botao_parar.clicked.connect(self._controller.parar)

        self.carregar_posicoes()

    # ----------------------------------------------------------------
    def _log(self, mensagem: str) -> None:
        self.texto_log.append(mensagem)

    def _conectar(self) -> None:
        porta = self.campo_porta.text().strip()
        try:
            self._controller.conectar(porta)
        except PortaSerialInvalidaError as exc:
            QMessageBox.critical(self, "Falha na conexão", str(exc))
            self._log(f"[ERRO] {exc}")
            return
        except RuntimeError as exc:
            QMessageBox.critical(self, "Erro inesperado", str(exc))
            self._log(f"[ERRO] {exc}")
            return

        self.label_status_conexao.setText(f"● Conectado em {porta}")
        self.label_status_conexao.setProperty("role", "status-ok")
        self._reaplicar_estilo(self.label_status_conexao)
        self.botao_conectar.setEnabled(False)
        self.botao_desconectar.setEnabled(True)
        self._log(f"[OK] Conectado à porta {porta}. Servos inicializados em 0°.")

    def _desconectar(self) -> None:
        self._controller.desconectar()
        self.label_status_conexao.setText("● Desconectado")
        self.label_status_conexao.setProperty("role", "status-error")
        self._reaplicar_estilo(self.label_status_conexao)
        self.botao_conectar.setEnabled(True)
        self.botao_desconectar.setEnabled(False)
        self._log("[INFO] Arduino desconectado.")

    @staticmethod
    def _reaplicar_estilo(widget: QWidget) -> None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)

    # ----------------------------------------------------------------
    def carregar_posicoes(self) -> None:
        selecionado = self.lista_posturas.currentItem()
        nome_selecionado = selecionado.text() if selecionado else None

        self.lista_posturas.blockSignals(True)
        self.lista_posturas.clear()
        nomes = listar_posturas()
        self.lista_posturas.addItems(nomes)
        self.lista_posturas.blockSignals(False)

        if nome_selecionado and nome_selecionado in nomes:
            itens = self.lista_posturas.findItems(nome_selecionado, Qt.MatchExactly)
            if itens:
                self.lista_posturas.setCurrentItem(itens[0])
        elif nomes:
            self.lista_posturas.setCurrentRow(0)
        else:
            self.texto_vetor.clear()
            self._postura_atual = None

    def _selecionar_postura(self, nome: str) -> None:
        if not nome:
            return
        try:
            postura = carregar_posicoes(nome)
        except (PosturaNaoEncontradaError, VetorInvalidoError) as exc:
            QMessageBox.warning(self, "Erro ao carregar postura", str(exc))
            return
        self._postura_atual = postura
        self.texto_vetor.setPlainText(gerar_vetor(postura))

    def _log_angulo_enviado(self, motor_id: str, angulo: int) -> None:
        self._log(f"[ENVIO] {motor_id} -> {angulo}°")

    # ----------------------------------------------------------------
    def executar_posicoes(self) -> None:
        """Executa a postura carregada no Arduino real, com tratamento de erros."""
        if self._postura_atual is None:
            QMessageBox.information(self, "Nenhuma postura", "Selecione uma postura na lista antes de executar.")
            return

        try:
            self._controller.executar_posicoes(self._postura_atual, bloqueante=False)
            self._log(f"[INFO] Executando postura '{self._postura_atual.nome}' no Arduino...")
        except ArduinoNaoConectadoError as exc:
            QMessageBox.warning(self, "Arduino não conectado", str(exc))
            self._log(f"[ERRO] {exc}")
