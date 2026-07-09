"""
servo_widget.py
------------------
Widget visual de um "servo virtual": uma base circular com um braço
que rotaciona conforme o ângulo atual, além de rótulos com nome do
motor, ângulo e velocidade. Usado nas abas de Gravação e Simulação
para dar feedback visual em tempo real.
"""

from __future__ import annotations

import math

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from config import ANGLE_MAX


class _ServoDial(QWidget):
    """Desenha a base do servo e o braço rotativo, indicando o ângulo."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._angulo = 0
        self.setMinimumSize(120, 120)

    def definir_angulo(self, angulo: int) -> None:
        self._angulo = max(0, min(ANGLE_MAX, angulo))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (nome exigido pelo Qt)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        lado = min(self.width(), self.height()) - 10
        rect = QRectF(
            (self.width() - lado) / 2,
            (self.height() - lado) / 2,
            lado,
            lado,
        )
        centro = rect.center()
        raio = lado / 2

        # Arco de fundo indicando a faixa 0-180
        pen_fundo = QPen(QColor("#2c303c"), 8)
        pen_fundo.setCapStyle(Qt.RoundCap)
        painter.setPen(pen_fundo)
        painter.drawArc(rect, 0 * 16, 180 * 16)

        # Arco preenchido até o ângulo atual
        pen_arco = QPen(QColor("#38bdf8"), 8)
        pen_arco.setCapStyle(Qt.RoundCap)
        painter.setPen(pen_arco)
        painter.drawArc(rect, 180 * 16, -int(self._angulo * 16))

        # Base circular central
        painter.setPen(QPen(QColor("#3a3f4d"), 2))
        painter.setBrush(QBrush(QColor("#14161c")))
        raio_base = raio * 0.28
        painter.drawEllipse(centro, raio_base, raio_base)

        # Braço do servo (aponta de acordo com o ângulo, 0=esquerda, 180=direita)
        angulo_rad = math.radians(180 - self._angulo)
        comprimento = raio * 0.85
        ponta_x = centro.x() + comprimento * math.cos(angulo_rad)
        ponta_y = centro.y() - comprimento * math.sin(angulo_rad)

        pen_braco = QPen(QColor("#7dd3fc"), 5)
        pen_braco.setCapStyle(Qt.RoundCap)
        painter.setPen(pen_braco)
        painter.drawLine(centro, type(centro)(ponta_x, ponta_y))

        painter.setPen(QPen(QColor("#e6e6e6"), 1))
        painter.setBrush(QBrush(QColor("#38bdf8")))
        painter.drawEllipse(type(centro)(ponta_x, ponta_y), 5, 5)

        painter.end()


class ServoWidget(QFrame):
    """Painel completo de um servo: desenho + rótulos de nome/ângulo/velocidade."""

    def __init__(self, motor_id: str, nome: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.motor_id = motor_id
        self.setObjectName("servoWidgetFrame")
        self.setStyleSheet(
            "#servoWidgetFrame { background-color: #20232d; border: 1px solid #2c303c; "
            "border-radius: 10px; }"
        )

        self._dial = _ServoDial(self)
        self._label_nome = QLabel(nome or motor_id, self)
        self._label_nome.setAlignment(Qt.AlignCenter)
        fonte_nome = QFont()
        fonte_nome.setBold(True)
        self._label_nome.setFont(fonte_nome)

        self._label_info = QLabel(f"{motor_id} · 0°  ·  vel 5", self)
        self._label_info.setAlignment(Qt.AlignCenter)
        self._label_info.setProperty("role", "hint")

        layout = QVBoxLayout(self)
        layout.addWidget(self._dial)
        layout.addWidget(self._label_nome)
        layout.addWidget(self._label_info)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(4)

        self._angulo = 0
        self._velocidade = 5

    def atualizar(self, angulo: int | None = None, nome: str | None = None, velocidade: int | None = None) -> None:
        """Atualiza a representação visual do servo virtual."""
        if angulo is not None:
            self._angulo = angulo
            self._dial.definir_angulo(angulo)
        if nome is not None:
            self._label_nome.setText(nome)
        if velocidade is not None:
            self._velocidade = velocidade

        self._label_info.setText(f"{self.motor_id} · {self._angulo}°  ·  vel {self._velocidade}")
