"""
main.py
-------
Ponto de entrada da aplicação. Inicializa a interface gráfica PySide6
com as 3 abas (Gravação, Simulação, Arduino).

Uso:
    python src/main.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Garante que os módulos do pacote (config, models, ui, ...) sejam
# encontrados independentemente do diretório a partir do qual o
# script é executado.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow
from ui.styles import APP_STYLESHEET


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLESHEET)

    janela = MainWindow()
    janela.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
