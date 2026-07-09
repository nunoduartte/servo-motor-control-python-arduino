"""
simulation_tab.py
--------------------
Aba 2 - Execução de posturas salvas em modo simulação (sem Arduino).

Lista as posturas salvas em logs/, permite navegar entre elas,
visualizar o vetor de controle carregado e executá-lo com movimento
suave nos servos virtuais, respeitando ângulos, velocidades, ordem de
execução e modo (sequencial/simultâneo) salvos no vetor.
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Qt
from PySide6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from config import MOTOR_IDS
from models import Posture
from posture_repository import (
    PosturaNaoEncontradaError,
    carregar_posicoes,
    listar_posturas,
)
from simulation_engine import SimulationEngine
from ui.servo_widget import ServoWidget
from vector_codec import VetorInvalidoError


class _PonteVisual(QObject):
    """Repassa atualizações de ângulo vindas de outra thread para a UI (thread-safe)."""

    angulo_atualizado = Signal(str, int)


class SimulationTab(QWidget):
    """Aba de execução de posturas salvas em modo simulação."""

    def __init__(self, simulation_engine: SimulationEngine, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._sim = simulation_engine
        self._postura_atual: Posture | None = None
        self._servo_widgets: dict[str, ServoWidget] = {}

        self._ponte = _PonteVisual()
        self._ponte.angulo_atualizado.connect(self._atualizar_servo_visual, Qt.QueuedConnection)
        self._sim.registrar_callback_visual(
            lambda motor_id, angulo: self._ponte.angulo_atualizado.emit(motor_id, angulo)
        )

        layout_principal = QHBoxLayout(self)

        # ------------------------------------------------------------
        # Coluna esquerda: lista de posturas + vetor + ações
        # ------------------------------------------------------------
        coluna_esquerda = QVBoxLayout()

        grupo_lista = QGroupBox("Posturas salvas (logs/)")
        layout_lista = QVBoxLayout(grupo_lista)
        self.lista_posturas = QListWidget()
        self.lista_posturas.currentTextChanged.connect(self._selecionar_postura)
        layout_lista.addWidget(self.lista_posturas)

        linha_botoes_lista = QHBoxLayout()
        self.botao_atualizar = QPushButton("Atualizar lista")
        self.botao_atualizar.setProperty("variant", "secondary")
        self.botao_anterior = QPushButton("◀ Anterior")
        self.botao_anterior.setProperty("variant", "secondary")
        self.botao_proximo = QPushButton("Próximo ▶")
        self.botao_proximo.setProperty("variant", "secondary")
        linha_botoes_lista.addWidget(self.botao_atualizar)
        linha_botoes_lista.addWidget(self.botao_anterior)
        linha_botoes_lista.addWidget(self.botao_proximo)
        layout_lista.addLayout(linha_botoes_lista)

        coluna_esquerda.addWidget(grupo_lista, stretch=2)

        grupo_vetor = QGroupBox("Vetor de controle carregado")
        layout_vetor = QVBoxLayout(grupo_vetor)
        self.texto_vetor = QTextEdit()
        self.texto_vetor.setProperty("role", "preview")
        self.texto_vetor.setReadOnly(True)
        self.texto_vetor.setPlaceholderText("Selecione uma postura na lista para visualizar o vetor.")
        layout_vetor.addWidget(self.texto_vetor)
        coluna_esquerda.addWidget(grupo_vetor, stretch=1)

        self.botao_executar = QPushButton("Executar em simulação")
        self.botao_executar.setProperty("variant", "success")
        self.botao_parar = QPushButton("Parar execução")
        self.botao_parar.setProperty("variant", "danger")
        linha_executar = QHBoxLayout()
        linha_executar.addWidget(self.botao_executar)
        linha_executar.addWidget(self.botao_parar)
        coluna_esquerda.addLayout(linha_executar)

        self.label_status = QLabel("Nenhuma postura carregada.")
        self.label_status.setProperty("role", "hint")
        coluna_esquerda.addWidget(self.label_status)

        layout_principal.addLayout(coluna_esquerda, stretch=3)

        # ------------------------------------------------------------
        # Coluna direita: visualização dos servos virtuais
        # ------------------------------------------------------------
        grupo_visual = QGroupBox("Servos virtuais (simulação)")
        grid_visual = QGridLayout(grupo_visual)
        for indice, motor_id in enumerate(MOTOR_IDS):
            widget = ServoWidget(motor_id, nome=motor_id)
            self._servo_widgets[motor_id] = widget
            grid_visual.addWidget(widget, indice // 2, indice % 2)
        layout_principal.addWidget(grupo_visual, stretch=2)

        # Conexões
        self.botao_atualizar.clicked.connect(self.carregar_posicoes)
        self.botao_anterior.clicked.connect(self._ir_anterior)
        self.botao_proximo.clicked.connect(self._ir_proximo)
        self.botao_executar.clicked.connect(self.executar_posicoes)
        self.botao_parar.clicked.connect(self._sim.parar)

        self.carregar_posicoes()

    # ----------------------------------------------------------------
    def carregar_posicoes(self) -> None:
        """Recarrega a lista de posturas disponíveis na pasta logs/."""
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
            self.label_status.setText("Nenhuma postura salva encontrada em logs/.")

    def _selecionar_postura(self, nome: str) -> None:
        if not nome:
            return
        try:
            postura = carregar_posicoes(nome)
        except (PosturaNaoEncontradaError, VetorInvalidoError) as exc:
            QMessageBox.warning(self, "Erro ao carregar postura", str(exc))
            return

        self._postura_atual = postura
        from vector_codec import gerar_vetor

        self.texto_vetor.setPlainText(gerar_vetor(postura))
        self.label_status.setText(f"Postura '{postura.nome}' carregada.")

    def _ir_anterior(self) -> None:
        linha = self.lista_posturas.currentRow()
        if linha > 0:
            self.lista_posturas.setCurrentRow(linha - 1)

    def _ir_proximo(self) -> None:
        linha = self.lista_posturas.currentRow()
        if linha < self.lista_posturas.count() - 1:
            self.lista_posturas.setCurrentRow(linha + 1)

    def _atualizar_servo_visual(self, motor_id: str, angulo: int) -> None:
        widget = self._servo_widgets.get(motor_id)
        if widget is None:
            return
        nome = None
        velocidade = None
        if self._postura_atual and motor_id in self._postura_atual.motores:
            motor = self._postura_atual.motores[motor_id]
            nome = motor.nome
            velocidade = motor.velocidade
        widget.atualizar(angulo=angulo, nome=nome, velocidade=velocidade)

    def executar_posicoes(self) -> None:
        """Executa a postura atualmente carregada em modo simulação."""
        if self._postura_atual is None:
            QMessageBox.information(self, "Nenhuma postura", "Selecione uma postura na lista antes de executar.")
            return
        self.label_status.setText(f"Executando '{self._postura_atual.nome}' em simulação...")
        self._sim.simular_movimento(self._postura_atual, bloqueante=False)
