import sys
import os
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QTranslator, QLocale
from PySide6.QtGui import QIcon

from app.main_window import MainWindow
from app.profile_manager import ProfileManager
from app.midi_handler import MidiHandler
# In main.py, add this import at the top:
from app.theme import apply_dark_theme


def setup_translator(app):
    """Set up translation for the application"""
    translator = QTranslator()
    locale = QLocale.system().name()
    
    # Try to load translation file
    translation_path = Path(__file__).parent / 'i18n'
    if translator.load(f'midi_mapper_{locale}', str(translation_path)):
        app.installTranslator(translator)
    
    return app

def main():
    # Enable high DPI scaling
    if hasattr(Qt, 'AA_EnableHighDpiScaling'):
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, 'AA_UseHighDpiPixmaps'):
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    # Create application
    app = QApplication(sys.argv)
    apply_dark_theme(app)
    app.setApplicationName("MIDI Mapper")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("MIDI Tools")
    
    # Set up translations
    app = setup_translator(app)
    
    # Initialize components
    profile_manager = ProfileManager()
    midi_handler = MidiHandler()
    
    # Create and show main window
    window = MainWindow(profile_manager, midi_handler)
    window.show()
    
    # Start the application
    sys.exit(app.exec())
    
if __name__ == "__main__":
    main()
