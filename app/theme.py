from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette, QColor

def apply_dark_theme(app: QApplication):
    """Apply a dark theme to the application"""
    dark_palette = QPalette()

    # Base colors
    dark_palette.setColor(QPalette.Window, QColor(53, 53, 53))
    dark_palette.setColor(QPalette.WindowText, QColor(255, 255, 255))
    dark_palette.setColor(QPalette.Base, QColor(25, 25, 25))
    dark_palette.setColor(QPalette.AlternateBase, QColor(53, 53, 53))
    dark_palette.setColor(QPalette.ToolTipBase, QColor(255, 255, 220))
    dark_palette.setColor(QPalette.ToolTipText, QColor(0, 0, 0))
    dark_palette.setColor(QPalette.Text, QColor(255, 255, 255))
    dark_palette.setColor(QPalette.Button, QColor(53, 53, 53))
    dark_palette.setColor(QPalette.ButtonText, QColor(255, 255, 255))
    dark_palette.setColor(QPalette.BrightText, QColor(255, 0, 0))
    dark_palette.setColor(QPalette.Link, QColor(42, 130, 218))
    dark_palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
    dark_palette.setColor(QPalette.HighlightedText, QColor(0, 0, 0))

    # Disabled state colors
    dark_palette.setColor(QPalette.Disabled, QPalette.Text, QColor(127, 127, 127))
    dark_palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(127, 127, 127))

    app.setPalette(dark_palette)

    # Custom stylesheet for a more modern look
    app.setStyleSheet("""
        QWidget {
            color: #ffffff;
            background-color: #353535;
        }
        QToolTip {
            color: #000000;
            background-color: #ffffdc;
            border: 1px solid white;
        }
        QToolBar {
            border: 1px solid #2e2e2e;
        }
        QMenu {
            background-color: #353535;
            border: 1px solid #2e2e2e;
        }
        QMenu::item:selected {
            background-color: #2a82da;
        }
        QTableWidget {
            gridline-color: #6a6a6a;
        }
        QHeaderView::section {
            background-color: #4a4a4a;
            padding: 4px;
            border: 1px solid #6a6a6a;
        }
        QPushButton {
            background-color: #4a4a4a;
            border: 1px solid #6a6a6a;
            padding: 5px;
            min-width: 70px;
        }
        QPushButton:hover {
            background-color: #5a5a5a;
        }
        QPushButton:pressed {
            background-color: #2a82da;
        }
        QComboBox {
            background-color: #4a4a4a;
            border: 1px solid #6a6a6a;
            padding: 5px;
        }
        QSplitter::handle {
            background-color: #4a4a4a;
        }
    """)
