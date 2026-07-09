"""
main_window.py
-----------------
Janela principal da aplicação: agrupa as 3 abas (Gravação, Simulação,
Arduino) em um QTabWidget e compartilha as instâncias dos motores de
simulação/controle entre elas.
"""

from __future__ import annotations

from PySide6.QtWidgets import QMainWindow, QStatusBar, QTabWidget

from firmata_controller import FirmataController
from simulation_engine import SimulationEngine
from ui.arduino_tab import ArduinoTab
from ui.recording_tab import RecordingTab
from ui.simulation_tab import SimulationTab


class MainWindow(QMainWindow):
    """Janela principal do Controle de Servomotores - Python + Arduino."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Controle de Servomotores - Python + Arduino (Firmata)")
        self.resize(1180, 760)

        self._simulation_engine = SimulationEngine()
        self._firmata_controller = FirmataController()

        abas = QTabWidget()
        self.aba_gravacao = RecordingTab(self._simulation_engine)
        self.aba_simulacao = SimulationTab(self._simulation_engine)
        self.aba_arduino = ArduinoTab(self._firmata_controller)

        abas.addTab(self.aba_gravacao, "1. Gravação de Posturas")
        abas.addTab(self.aba_simulacao, "2. Simulação")
        abas.addTab(self.aba_arduino, "3. Arduino Real")

        # Ao trocar de aba, recarrega a lista de posturas salvas
        abas.currentChanged.connect(self._ao_trocar_aba)

        self.setCentralWidget(abas)
        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage(
            "Projeto didático de Sistemas Digitais - controle de 6 servomotores via PWM/Firmata"
        )

    def _ao_trocar_aba(self, indice: int) -> None:
        if indice == 1:
            self.aba_simulacao.carregar_posicoes()
        elif indice == 2:
            self.aba_arduino.carregar_posicoes()

    def closeEvent(self, event) -> None:  # noqa: N802 (nome exigido pelo Qt)
        self._simulation_engine.parar()
        self._firmata_controller.desconectar()
        super().closeEvent(event)
