from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel,
    QComboBox, QLineEdit, QPushButton, QSpinBox, QCheckBox,
    QGroupBox, QTabWidget, QWidget, QMessageBox, QKeySequenceEdit, 
    QStackedWidget, QTextEdit
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QKeySequence, QKeyEvent

class KeySequenceEdit(QKeySequenceEdit):
    """Custom key sequence editor that handles key combinations"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setClearButtonEnabled(True)
        self.setMaximumSequenceLength(1)  # Only allow single key combinations
        
    def keyPressEvent(self, event: QKeyEvent):
        # Ignore single modifier keys
        if event.key() in (Qt.Key_Shift, Qt.Key_Control, Qt.Key_Alt, Qt.Key_Meta):
            return
            
        # Get the current modifiers and key
        modifiers = event.modifiers()
        key = event.key()
        
        # Create a key combination string
        key_str = ""
        
        # Add modifiers
        if modifiers & Qt.ControlModifier:
            key_str += "Ctrl+"
        if modifiers & Qt.AltModifier:
            key_str += "Alt+"
        if modifiers & Qt.ShiftModifier:
            key_str += "Shift+"
        if modifiers & Qt.MetaModifier:
            key_str += "Meta+"
            
        # Add the key name
        key_name = QKeySequence(key).toString()
        key_str += key_name
        
        # Create the key sequence from string
        key_sequence = QKeySequence(key_str)
        self.setKeySequence(key_sequence)

class BindingEditor(QDialog):
    """Dialog for creating/editing MIDI bindings"""
    
    binding_saved = Signal(dict)  # Emitted when binding is saved
    
    # Available action types
    ACTION_TYPES = [
        ('key_combination', 'Keyboard Shortcut'),
        ('text', 'Insert Text'),
        ('command', 'Run Command'),
        ('volume', 'Volume Control'),
        ('media', 'Media Control'),
        ('mouse', 'Mouse Action'),
        ('script', 'Python Script')
    ]
    
    # Media control actions
    MEDIA_ACTIONS = [
        ('play_pause', 'Play/Pause'),
        ('next_track', 'Next Track'),
        ('prev_track', 'Previous Track'),
        ('volume_up', 'Volume Up'),
        ('volume_down', 'Volume Down'),
        ('mute', 'Mute')
    ]
    
    # Mouse actions
    MOUSE_ACTIONS = [
        ('left_click', 'Left Click'),
        ('right_click', 'Right Click'),
        ('middle_click', 'Middle Click'),
        ('scroll_up', 'Scroll Up'),
        ('scroll_down', 'Scroll Down')
    ]
    
    def __init__(self, parent=None, binding_data=None):
        super().__init__(parent)
        self.binding_data = binding_data or {}
        self.setWindowTitle("Edit Binding" if binding_data else "Add Binding")
        self.setMinimumSize(500, 400)
        
        self.setup_ui()
        self.setup_connections()
        
        # Load binding data if provided
        if binding_data:
            self.load_binding_data(binding_data)
    
    def setup_ui(self):
        """Set up the user interface"""
        layout = QVBoxLayout(self)
        
        # Main tabs
        self.tabs = QTabWidget()
        
        # MIDI Event Tab
        midi_tab = QWidget()
        midi_layout = QFormLayout(midi_tab)
        
        # MIDI Event Type
        self.event_type_combo = QComboBox()
        self.event_type_combo.addItems(['Note On/Off', 'Control Change', 'Program Change', 'Aftertouch'])
        midi_layout.addRow("Event Type:", self.event_type_combo)
        
        # MIDI Channel
        self.channel_spin = QSpinBox()
        self.channel_spin.setRange(1, 16)
        self.channel_spin.setValue(1)
        midi_layout.addRow("Channel:", self.channel_spin)
        
        # Note/Control Number
        self.note_control_spin = QSpinBox()
        self.note_control_spin.setRange(0, 127)
        midi_layout.addRow("Note/Control #:", self.note_control_spin)
        
        # Value (for control change)
        self.value_spin = QSpinBox()
        self.value_spin.setRange(0, 127)
        self.value_spin.setValue(127)  # Default to max
        midi_layout.addRow("Value (0-127):", self.value_spin)
        
        # Enable/Disable
        self.enabled_check = QCheckBox("Enabled")
        self.enabled_check.setChecked(True)
        midi_layout.addRow(self.enabled_check)
        
        # Add MIDI tab
        self.tabs.addTab(midi_tab, "MIDI Event")
        
        # Action Tab
        action_tab = QWidget()
        action_layout = QVBoxLayout(action_tab)
        
        # Action Type
        self.action_type_combo = QComboBox()
        for action_id, action_name in self.ACTION_TYPES:
            self.action_type_combo.addItem(action_name, action_id)
        
        action_form = QFormLayout()
        action_form.addRow("Action Type:", self.action_type_combo)
        
        # Action Name
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Enter a name for this binding")
        action_form.addRow("Name:", self.name_edit)
        
        # Action-specific widgets
        self.action_stack = QStackedWidget()
        
        # Keyboard Shortcut
        self.keyboard_widget = QWidget()
        keyboard_layout = QVBoxLayout(self.keyboard_widget)
        self.key_sequence_edit = KeySequenceEdit()
        keyboard_layout.addWidget(QLabel("Press the key combination:"))
        keyboard_layout.addWidget(self.key_sequence_edit)
        self.action_stack.addWidget(self.keyboard_widget)
        
        # Insert Text
        self.text_widget = QWidget()
        text_layout = QVBoxLayout(self.text_widget)
        self.text_edit = QLineEdit()
        self.text_edit.setPlaceholderText("Enter text to insert")
        text_layout.addWidget(QLabel("Text to insert:"))
        text_layout.addWidget(self.text_edit)
        self.action_stack.addWidget(self.text_widget)
        
        # Run Command
        self.command_widget = QWidget()
        command_layout = QVBoxLayout(self.command_widget)
        self.command_edit = QLineEdit()
        self.command_edit.setPlaceholderText("Enter command to run")
        command_layout.addWidget(QLabel("Command:"))
        command_layout.addWidget(self.command_edit)
        self.action_stack.addWidget(self.command_widget)
        
        # Volume Control
        self.volume_widget = QWidget()
        volume_layout = QVBoxLayout(self.volume_widget)
        self.volume_action_combo = QComboBox()
        self.volume_action_combo.addItems(["Volume Up", "Volume Down", "Mute Toggle"])
        volume_layout.addWidget(QLabel("Volume Action:"))
        volume_layout.addWidget(self.volume_action_combo)
        self.action_stack.addWidget(self.volume_widget)
        
        # Media Control
        self.media_widget = QWidget()
        media_layout = QVBoxLayout(self.media_widget)
        self.media_action_combo = QComboBox()
        for action_id, action_name in self.MEDIA_ACTIONS:
            self.media_action_combo.addItem(action_name, action_id)
        media_layout.addWidget(QLabel("Media Action:"))
        media_layout.addWidget(self.media_action_combo)
        self.action_stack.addWidget(self.media_widget)
        
        # Mouse Action
        self.mouse_widget = QWidget()
        mouse_layout = QVBoxLayout(self.mouse_widget)
        self.mouse_action_combo = QComboBox()
        for action_id, action_name in self.MOUSE_ACTIONS:
            self.mouse_action_combo.addItem(action_name, action_id)
        mouse_layout.addWidget(QLabel("Mouse Action:"))
        mouse_layout.addWidget(self.mouse_action_combo)
        self.action_stack.addWidget(self.mouse_widget)
        
        # Python Script
        self.script_widget = QWidget()
        script_layout = QVBoxLayout(self.script_widget)
        self.script_edit = QTextEdit()
        self.script_edit.setPlaceholderText("Enter Python code")
        script_layout.addWidget(QLabel("Python Script:"))
        script_layout.addWidget(self.script_edit)
        self.action_stack.addWidget(self.script_widget)
        
        # Add action widgets to layout
        action_form.addRow(self.action_stack)
        action_layout.addLayout(action_form)
        
        # Add action tab
        self.tabs.addTab(action_tab, "Action")
        
        # Add tabs to main layout
        layout.addWidget(self.tabs)
        
        # Buttons
        button_layout = QHBoxLayout()
        self.save_button = QPushButton("Save")
        self.cancel_button = QPushButton("Cancel")
        button_layout.addStretch()
        button_layout.addWidget(self.save_button)
        button_layout.addWidget(self.cancel_button)
        
        layout.addLayout(button_layout)
    
    def setup_connections(self):
        """Set up signal/slot connections"""
        self.action_type_combo.currentIndexChanged.connect(self.on_action_type_changed)
        self.save_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)
    
    def on_action_type_changed(self, index):
        """Handle action type change"""
        action_id = self.action_type_combo.currentData()
        
        # Map action type to stack index
        action_map = {
            'key_combination': 0,
            'text': 1,
            'command': 2,
            'volume': 3,
            'media': 4,
            'mouse': 5,
            'script': 6
        }
        
        self.action_stack.setCurrentIndex(action_map.get(action_id, 0))
    
    def load_binding_data(self, data):
        """Load binding data into the form"""
        # Basic info
        self.name_edit.setText(data.get('name', ''))
        self.enabled_check.setChecked(data.get('enabled', True))
        
        # MIDI Event
        midi_event = data.get('midi_event', {})
        event_type = midi_event.get('type', 'note_on')
        
        if event_type in ['note_on', 'note_off']:
            self.event_type_combo.setCurrentText('Note On/Off')
        elif event_type == 'control_change':
            self.event_type_combo.setCurrentText('Control Change')
        elif event_type == 'program_change':
            self.event_type_combo.setCurrentText('Program Change')
        elif event_type == 'aftertouch':
            self.event_type_combo.setCurrentText('Aftertouch')
        
        self.channel_spin.setValue(midi_event.get('channel', 1))
        self.note_control_spin.setValue(midi_event.get('data1', 0))
        self.value_spin.setValue(midi_event.get('data2', 127))
        
        # Action
        action_type = data.get('action_type', 'key_combination')
        action_data = data.get('action_data', {})
        
        # Set action type
        index = self.action_type_combo.findData(action_type)
        if index >= 0:
            self.action_type_combo.setCurrentIndex(index)
        
        # Load action data
        if action_type == 'key_combination':
            key_sequence = QKeySequence(action_data.get('keys', ''))
            self.key_sequence_edit.setKeySequence(key_sequence)
        elif action_type == 'text':
            self.text_edit.setText(action_data.get('text', ''))
        elif action_type == 'command':
            self.command_edit.setText(action_data.get('command', ''))
        elif action_type == 'volume':
            volume_action = action_data.get('action', 'volume_up')
            index = self.volume_action_combo.findText(volume_action.title().replace('_', ' '))
            if index >= 0:
                self.volume_action_combo.setCurrentIndex(index)
        elif action_type == 'media':
            media_action = action_data.get('action', 'play_pause')
            index = self.media_action_combo.findData(media_action)
            if index >= 0:
                self.media_action_combo.setCurrentIndex(index)
        elif action_type == 'mouse':
            mouse_action = action_data.get('action', 'left_click')
            index = self.mouse_action_combo.findData(mouse_action)
            if index >= 0:
                self.mouse_action_combo.setCurrentIndex(index)
        elif action_type == 'script':
            self.script_edit.setText(action_data.get('code', ''))

    def get_binding_data(self) -> dict:
        """Get the binding data from the form"""
        try:
            # Initialize data with default values
            data = {
                'name': '',
                'midi_type': 'note_on',
                'channel': 1,
                'action_type': 'key_combination',
                'enabled': True
            }
            
            # Update with UI values if widgets exist
            if hasattr(self, 'name_edit') and self.name_edit:
                data['name'] = self.name_edit.text().strip() or 'Unnamed Binding'
                
            if hasattr(self, 'midi_type_combo') and self.midi_type_combo:
                data['midi_type'] = self.midi_type_combo.currentText().lower()
                
            if hasattr(self, 'channel_spin') and self.channel_spin:
                data['channel'] = self.channel_spin.value()
                
            if hasattr(self, 'action_type_combo') and self.action_type_combo:
                data['action_type'] = self.action_type_combo.currentData() or 'key_combination'
                
            if hasattr(self, 'enabled_check') and self.enabled_check:
                data['enabled'] = self.enabled_check.isChecked()
            
            # Add MIDI note/control number if applicable
            if hasattr(self, 'note_spin') and self.note_spin:
                data['note'] = self.note_spin.value()
            
            # Add action-specific data
            action_type = data['action_type']
            if action_type == 'key_combination' and hasattr(self, 'key_sequence_edit'):
                key_sequence = self.key_sequence_edit.keySequence()
                if not key_sequence.isEmpty():
                    data['key_sequence'] = key_sequence.toString()
                else:
                    QMessageBox.warning(self, 'Warning', 'Please set a key combination')
                    return None
            elif action_type == 'text':
                data['text'] = self.text_edit.text()
            elif action_type == 'command':
                data['command'] = self.command_edit.text()
            elif action_type == 'volume':
                action_text = self.volume_action_combo.currentText().lower()
                data['action'] = action_text.replace(' ', '_')
            elif action_type == 'media':
                data['action'] = self.media_action_combo.currentData()
            elif action_type == 'mouse':
                data['action'] = self.mouse_action_combo.currentData()
            elif action_type == 'script':
                data['code'] = self.script_edit.toPlainText()
            
            # Add MIDI event data
            midi_event = {
                'type': self.get_midi_event_type(),
                'channel': self.channel_spin.value(),
                'data1': self.note_control_spin.value(),
                'data2': self.value_spin.value()
            }
            data['midi_event'] = midi_event
            
            print(f"Binding data prepared: {data}")
            return data
            
        except Exception as e:
            print(f"Error getting binding data: {e}")
            QMessageBox.critical(self, 'Error', f'Failed to get binding data: {str(e)}')
            return None

    def get_midi_event_type(self):
        """Get the MIDI event type from the UI"""
        try:
            # Default to note_on if midi_type_combo doesn't exist
            if not hasattr(self, 'midi_type_combo') or not self.midi_type_combo:
                return 'note_on'
                
            # Get the current text and convert to lowercase for comparison
            event_type = self.midi_type_combo.currentText().lower()
            
            # Map the event type to the corresponding MIDI message type
            if not event_type:
                return 'note_on'
            elif 'note' in event_type:
                return 'note_on'  # Will be toggled based on value
            elif 'control' in event_type:
                return 'control_change'
            elif 'program' in event_type:
                return 'program_change'
            elif 'aftertouch' in event_type:
                return 'aftertouch'
                
            return 'note_on'  # Default fallback
            
        except Exception as e:
            print(f"Error getting MIDI event type: {e}")
            return 'note_on'  # Return a safe default

    def accept(self):
        """Handle dialog accept"""
        try:
            # Validate input
            if hasattr(self, 'name_edit') and self.name_edit:
                if not self.name_edit.text().strip():
                    QMessageBox.warning(self, "Validation Error", "Please enter a name for this binding.")
                    return
            
            # Get binding data
            binding_data = self.get_binding_data()
            
            # Validate binding data
            if not binding_data:
                QMessageBox.warning(self, "Error", "Invalid binding data. Please check your input.")
                return
                
            # Emit signal with binding data
            if hasattr(self, 'binding_saved'):
                self.binding_saved.emit(binding_data)
                
            # Close the dialog
            super().accept()
            
        except Exception as e:
            print(f"Error in accept: {e}")
            QMessageBox.critical(self, "Error", f"Failed to save binding: {str(e)}")
    
    def get_action_data(self):
        """Get action data based on the selected action type"""
        action_type = self.action_type_combo.currentData()
        
        if action_type == 'key_combination':
            return {
                'keys': self.key_sequence_edit.keySequence().toString()
            }
        elif action_type == 'text':
            return {
                'text': self.text_edit.text()
            }
        elif action_type == 'command':
            return {
                'command': self.command_edit.text()
            }
        elif action_type == 'volume':
            action_text = self.volume_action_combo.currentText().lower()
            action = action_text.replace(' ', '_')
            return {
                'action': action
            }
        elif action_type == 'media':
            return {
                'action': self.media_action_combo.currentData()
            }
        elif action_type == 'mouse':
            return {
                'action': self.mouse_action_combo.currentData()
            }
        elif action_type == 'script':
            return {
                'code': self.script_edit.toPlainText()
            }
        return {}
    
    def accept(self):
        """Handle dialog accept"""
        # Validate input
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Validation Error", "Please enter a name for this binding.")
            return
        
        # Emit signal with binding data
        self.binding_saved.emit(self.get_binding_data())
        super().accept()

if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # Test with sample data
    test_data = {
        'name': 'Test Binding',
        'enabled': True,
        'midi_event': {
            'type': 'note_on',
            'channel': 0,
            'data1': 60,  # Middle C
            'data2': 127  # Full velocity
        },
        'action_type': 'key_combination',
        'action_data': {
            'keys': 'Ctrl+C'
        }
    }
    
    dialog = BindingEditor(binding_data=test_data)
    if dialog.exec() == QDialog.Accepted:
        print("Binding saved:", dialog.get_binding_data())
    
    sys.exit()
