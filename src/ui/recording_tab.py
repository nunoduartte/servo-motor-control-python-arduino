"""
recording_tab.py
-------------------
Aba 1 - Gravação de posições dos servos / formação de dataset.

Permite ajustar manualmente o ângulo e a velocidade de cada um dos 6
servos, nomear os motores, definir a ordem de execução e o modo
(sequencial/simultâneo), gerar o vetor de controle e salvá-lo em
logs/. Também exibe os servos virtuais se movendo em tempo real
conforme os sliders são alterados.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from config import ANGLE_MAX, ANGLE_MIN, MOTOR_IDS, MOTOR_PIN_MAP, SPEED_MAX, SPEED_MIN
from models import ExecutionMode, MotorState, Posture
from posture_repository import salvar_postura
from simulation_engine import SimulationEngine
from ui.servo_widget import ServoWidget
from vector_codec import (
    AnguloInvalidoError,
    OrdemInvalidaError,
    VelocidadeInvalidaError,
    VetorInvalidoError,
    gerar_vetor,
    validar_ordem,
)


class _LinhaMotor(QWidget):
    """Uma linha de controle (nome, slider de ângulo, velocidade) para um motor."""

    def __init__(self, motor_id: str, on_mudanca, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.motor_id = motor_id
        self._on_mudanca = on_mudanca

        layout = QFormLayout(self)
        layout.setLabelAlignment(Qt.AlignLeft)

        cabecalho = QLabel(f"{motor_id}  (pino {MOTOR_PIN_MAP[motor_id]})")
        cabecalho.setProperty("role", "section")
        layout.addRow(cabecalho)

        self.campo_nome = QLineEdit(motor_id)
        self.campo_nome.setPlaceholderText("Nome do motor")
        self.campo_nome.textChanged.connect(self._emitir_mudanca)
        layout.addRow("Nome:", self.campo_nome)

        linha_slider = QHBoxLayout()
        self.slider_angulo = QSlider(Qt.Horizontal)
        self.slider_angulo.setRange(ANGLE_MIN, ANGLE_MAX)
        self.slider_angulo.setValue(ANGLE_MIN)
        self.label_angulo = QLabel("0°")
        self.label_angulo.setFixedWidth(38)
        self.slider_angulo.valueChanged.connect(self._angulo_mudou)
        linha_slider.addWidget(self.slider_angulo)
        linha_slider.addWidget(self.label_angulo)
        layout.addRow("Ângulo:", linha_slider)

        self.spin_velocidade = QSpinBox()
        self.spin_velocidade.setRange(SPEED_MIN, SPEED_MAX)
        self.spin_velocidade.setValue(5)
        self.spin_velocidade.valueChanged.connect(self._emitir_mudanca)
        layout.addRow("Velocidade (1-10):", self.spin_velocidade)

    def _angulo_mudou(self, valor: int) -> None:
        self.label_angulo.setText(f"{valor}°")
        self._emitir_mudanca()

    def _emitir_mudanca(self) -> None:
        self._on_mudanca(self.motor_id)

    def estado(self) -> MotorState:
        return MotorState(
            motor_id=self.motor_id,
            nome=self.campo_nome.text().strip() or self.motor_id,
            pino=MOTOR_PIN_MAP[self.motor_id],
            angulo=self.slider_angulo.value(),
            velocidade=self.spin_velocidade.value(),
        )


class RecordingTab(QWidget):
    """Aba de gravação de posições e formação do dataset de posturas."""

    def __init__(self, simulation_engine: SimulationEngine, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._sim = simulation_engine
        self._linhas: dict[str, _LinhaMotor] = {}
        self._servo_widgets: dict[str, ServoWidget] = {}

        layout_principal = QHBoxLayout(self)

        # ------------------------------------------------------------
        # Coluna esquerda: controles
        # ------------------------------------------------------------
        coluna_controles = QVBoxLayout()

        grupo_motores = QGroupBox("Controle individual dos motores")
        grid_motores = QGridLayout(grupo_motores)
        for indice, motor_id in enumerate(MOTOR_IDS):
            linha = _LinhaMotor(motor_id, self._motor_mudou)
            self._linhas[motor_id] = linha
            grid_motores.addWidget(linha, indice // 2, indice % 2)

        scroll_motores = QScrollArea()
        scroll_motores.setWidgetResizable(True)
        scroll_motores.setWidget(grupo_motores)
        coluna_controles.addWidget(scroll_motores, stretch=3)

        grupo_postura = QGroupBox("Configuração da postura")
        form_postura = QFormLayout(grupo_postura)

        self.campo_nome_postura = QLineEdit()
        self.campo_nome_postura.setPlaceholderText("Ex1")
        form_postura.addRow("Nome da postura:", self.campo_nome_postura)

        self.campo_ordem = QLineEdit("1-2-3-4-5-6")
        self.campo_ordem.setPlaceholderText("1-2-3-4-5-6")
        form_postura.addRow("Ordem de execução:", self.campo_ordem)

        linha_modo = QHBoxLayout()
        self.radio_sequencial = QRadioButton("Sequencial")
        self.radio_simultaneo = QRadioButton("Simultâneo")
        self.radio_sequencial.setChecked(True)
        linha_modo.addWidget(self.radio_sequencial)
        linha_modo.addWidget(self.radio_simultaneo)
        form_postura.addRow("Modo de execução:", linha_modo)

        coluna_controles.addWidget(grupo_postura)

        linha_botoes = QHBoxLayout()
        self.botao_gerar = QPushButton("Gerar vetor de controle")
        self.botao_salvar = QPushButton("Salvar postura")
        self.botao_salvar.setProperty("variant", "success")
        linha_botoes.addWidget(self.botao_gerar)
        linha_botoes.addWidget(self.botao_salvar)
        coluna_controles.addLayout(linha_botoes)

        self.botao_gerar.clicked.connect(self._gerar_vetor_preview)
        self.botao_salvar.clicked.connect(self._salvar_postura)

        grupo_preview = QGroupBox("Preview do vetor gerado")
        layout_preview = QVBoxLayout(grupo_preview)
        self.texto_preview = QTextEdit()
        self.texto_preview.setProperty("role", "preview")
        self.texto_preview.setReadOnly(True)
        self.texto_preview.setPlaceholderText("Clique em 'Gerar vetor de controle' para pré-visualizar.")
        self.texto_preview.setMaximumHeight(90)
        layout_preview.addWidget(self.texto_preview)
        coluna_controles.addWidget(grupo_preview)

        layout_principal.addLayout(coluna_controles, stretch=3)

        # ------------------------------------------------------------
        # Coluna direita: visualização dos servos virtuais
        # ------------------------------------------------------------
        grupo_visual = QGroupBox("Servos virtuais (tempo real)")
        grid_visual = QGridLayout(grupo_visual)
        for indice, motor_id in enumerate(MOTOR_IDS):
            widget = ServoWidget(motor_id, nome=motor_id)
            self._servo_widgets[motor_id] = widget
            grid_visual.addWidget(widget, indice // 2, indice % 2)

        layout_principal.addWidget(grupo_visual, stretch=2)

    # ----------------------------------------------------------------
    def _motor_mudou(self, motor_id: str) -> None:
        """Chamado sempre que um slider/nome/velocidade é alterado (atualiza UI)."""
        self.atualizar_interface(motor_id)

    def atualizar_interface(self, motor_id: str) -> None:
        """Reflete o estado atual do motor no servo virtual correspondente."""
        linha = self._linhas[motor_id]
        estado = linha.estado()
        self._sim.definir_angulo_manual(motor_id, estado.angulo)
        self._servo_widgets[motor_id].atualizar(
            angulo=estado.angulo, nome=estado.nome, velocidade=estado.velocidade
        )

    def _montar_postura_atual(self) -> Posture:
        nome_postura = self.campo_nome_postura.text().strip()
        if not nome_postura:
            raise VetorInvalidoError("Informe um nome para a postura.")

        motores = {motor_id: linha.estado() for motor_id, linha in self._linhas.items()}
        ordem = validar_ordem(self.campo_ordem.text().strip())
        modo = ExecutionMode.SEQUENCIAL if self.radio_sequencial.isChecked() else ExecutionMode.SIMULTANEO

        return Posture(nome=nome_postura, motores=motores, ordem=ordem, modo=modo)

    def _gerar_vetor_preview(self) -> None:
        try:
            postura = self._montar_postura_atual()
            vetor = gerar_vetor(postura)
            self.texto_preview.setPlainText(vetor)
        except (VetorInvalidoError, AnguloInvalidoError, VelocidadeInvalidaError, OrdemInvalidaError) as exc:
            QMessageBox.warning(self, "Vetor inválido", str(exc))

    def _salvar_postura(self) -> None:
        try:
            postura = self._montar_postura_atual()
            vetor = gerar_vetor(postura)
            self.texto_preview.setPlainText(vetor)
            caminho = salvar_postura(postura)
            QMessageBox.information(
                self, "Postura salva", f"Postura '{postura.nome}' salva com sucesso em:\n{caminho}"
            )
        except (VetorInvalidoError, AnguloInvalidoError, VelocidadeInvalidaError, OrdemInvalidaError) as exc:
            QMessageBox.warning(self, "Não foi possível salvar", str(exc))
        except OSError as exc:
            QMessageBox.critical(self, "Erro de arquivo", f"Falha ao salvar postura: {exc}")
