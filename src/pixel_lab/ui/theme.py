"""PixelLab editor palette. Dimensions are Qt logical pixels."""

STYLE = """
QPlainTextEdit, QComboBox, QSpinBox {
    background: #181a1d; border: 1px solid #414449; border-radius: 6px;
    padding: 6px; selection-background-color: #276354; }
QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus { border-color: #7ee0c1; }
QComboBox QAbstractItemView { background: #303338; selection-background-color: #276354; }
QPushButton#swatch { padding: 5px 6px; }
QWidget { color: #e6e9eb; font: 10pt "Microsoft YaHei UI"; }
QWidget#root, QFrame#rail, QFrame#tools, QFrame#bar, QFrame#footer { background: #202225; }
QFrame#rail { border-right: 1px solid #34373a; }
QFrame#bar { border-bottom: 1px solid #383b3e; }
QFrame#tools { border-left: 1px solid #34373a; }
QFrame#footer { border-top: 1px solid #34373a; }
QFrame#line { background: #373a3d; }
QLabel { background: transparent; }
QLabel#brand { font: bold 16pt "Segoe UI"; color: #f0f3f5; }
QLabel#heading { font-size: 13pt; font-weight: bold; }
QLabel#muted, QLabel#status { color: #adb4bb; font-size: 9pt; }
QLabel#file { font-size: 10pt; font-weight: bold; }
QLabel#state { color: #83dcbf; font-size: 9pt; }
QPushButton, QDoubleSpinBox, QToolButton {
    background: #303338; border: 1px solid #414449; border-radius: 6px;
    padding: 6px 12px; min-height: 20px; }
QPushButton:hover, QToolButton:hover, QDoubleSpinBox:hover { background: #404449; }
QPushButton:checked { color: #89e8c9; background: #244139; border-color: #487c70; }
QPushButton:pressed { background: #252b2b; }
QPushButton#primary { background: #7ee0c1; color: #0e2921; font-weight: bold; border-color: #7ee0c1; }
QPushButton#primary:hover { background: #a0efcf; }
QPushButton#primary:pressed { background: #68c7ac; }
QPushButton:disabled, QPushButton#primary:disabled, QDoubleSpinBox:disabled {
    color: #80858b; background: #282a2d; border: 1px solid #33363a; }
QPushButton#icon { padding: 4px; background: transparent; border: 1px solid transparent; }
QPushButton#icon:hover { background: #363b40; }
QPushButton#icon:pressed { background: #253f38; }
QPushButton[quick="true"] { padding: 6px 2px; }
QPushButton:focus, QToolButton:focus, QDoubleSpinBox:focus, QPushButton#icon:focus { border-color: #7ee0c1; }
QToolButton#tool { padding: 5px 0; font-size: 9pt; color: #bec4c9;
    background: transparent; border: none; border-radius: 8px; }
QToolButton#tool:checked:hover { background: #2a5145; }
QToolButton#tool:checked { background: #244139; color: #89e8c9; }
QToolButton#tool:disabled { color: #858b92; }
QDoubleSpinBox { background: #181a1d; font: 12pt "Segoe UI"; padding: 5px 6px; selection-background-color: #276354; }
QSlider::groove:horizontal { height: 4px; background: #4a4e52; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #76dbbd; border-radius: 2px; }
QSlider::handle:horizontal { background: #e1efec; width: 14px; margin: -5px 0; border-radius: 7px; }
QSlider::handle:horizontal:hover { background: #7ee0c1; }
QSlider::sub-page:horizontal:disabled { background: #474b50; }
QSlider::handle:horizontal:disabled { background: #64696f; }
QGraphicsView, QWidget#empty { background: #121416; border: none; }
QScrollArea { background: transparent; border: none; }
QScrollBar { background: #1b1d20; border: none; }
QScrollBar:vertical { width: 8px; }
QScrollBar:horizontal { height: 8px; }
QScrollBar::handle { background: #505458; border-radius: 4px; min-height: 24px; min-width: 24px; }
QScrollBar::handle:hover { background: #81868b; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QToolTip { color: #edf0f3; background: #33373b; padding: 5px; border: 1px solid #454c52; }
"""
