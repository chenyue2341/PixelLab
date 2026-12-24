"""Run PixelLab from the project checkout."""

import sys

from PySide6.QtWidgets import QApplication

from pixel_lab.ui import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("PixelLab")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
