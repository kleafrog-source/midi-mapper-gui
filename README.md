# MIDI Mapper GUI

A powerful and intuitive MIDI controller mapping application with a modern GUI, built with PySide6.

## Features

- 🎛️ Connect to any MIDI device
- 🎹 Visualize MIDI input in real-time
- ⚡ Create and manage multiple profiles
- 🔄 Map MIDI controls to keyboard shortcuts, text insertion, and more
- 🎨 Modern, customizable interface
- 🚀 Lightweight and fast

## Installation

1. Ensure you have Python 3.8+ installed
2. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```

## Running the Application

1. Connect your MIDI controller
2. Run the application:
   ```
   python main.py
   ```
3. Select your MIDI device from the dropdown
4. Start creating and managing your MIDI bindings!

## Project Structure

- `main.py` - Application entry point
- `app/` - Main application package
  - `main_window.py` - Main application window and UI
  - `midi_handler.py` - MIDI device communication
  - `profile_manager.py` - Profile management and persistence
  - `binding_editor.py` - Dialog for editing bindings (coming soon)
  - `resources/` - Icons and other resources

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
