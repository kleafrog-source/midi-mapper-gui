from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QLabel, QPushButton, QComboBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QStatusBar, QToolBar, QDockWidget, QMessageBox,
    QMenu, QSystemTrayIcon, QInputDialog, QStyle, QSizePolicy, QLineEdit, QApplication, QDialog
)
from PySide6.QtCore import Qt, QSize, Signal, Slot, QSettings, QTimer
from PySide6.QtGui import QAction, QIcon, QKeySequence, QGuiApplication

from .binding_editor import BindingEditor
from .profile_manager import Profile, Binding
import json
import os
import time
import subprocess
import pyautogui
import keyboard as kb
import psutil
from typing import Dict, List, Any, Optional

# Configure pyautogui
pyautogui.FAILSAFE = False  # Disable fail-safe to allow moving mouse to screen edges

from pathlib import Path

class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self, profile_manager, midi_handler, parent=None):
        super().__init__(parent)
        self.profile_manager = profile_manager
        self.midi_handler = midi_handler
        
        # Store bindings by ID for quick lookup
        self.bindings: Dict[str, Dict[str, Any]] = {}
        
        self.setWindowTitle("MIDI Mapper")
        self.setMinimumSize(1024, 768)
        
        # Setup UI
        self.setup_ui()
        
        # Connect signals
        self.setup_connections()
        
        # Initialize
        self.refresh_midi_devices()
        
        # Load default profile or create one
        self.load_default_profile()
        
        # Set up system tray
        self.setup_system_tray()
        
        # Load window state
        self.load_window_state()
    
    def setup_ui(self):
        """Initialize the user interface"""
        # Create central widget and main layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Set window icon
        app_icon = self.style().standardIcon(QStyle.SP_MediaPlay)
        self.setWindowIcon(app_icon)
        
        # Store the last MIDI message for click-to-bind
        self.last_midi_message = None
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Create splitter for resizable panels
        self.splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - Device visualization (placeholder for now)
        self.left_panel = QWidget()
        left_layout = QVBoxLayout(self.left_panel)
        left_layout.addWidget(QLabel("Device Visualization"))
        left_layout.addStretch()
        self.splitter.addWidget(self.left_panel)
        
        # Center panel - Bindings table and MIDI monitor
        self.center_panel = QWidget()
        center_layout = QVBoxLayout(self.center_panel)
        
        # Bindings table
        self.bindings_table = QTableWidget()
        self.bindings_table.setColumnCount(5)
        self.bindings_table.setHorizontalHeaderLabels([
            "MIDI Event", "Action Type", "Action", "Parameters", "Enabled"])
        self.bindings_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.bindings_table.horizontalHeader().setStretchLastSection(True)
        
        # MIDI Monitor
        self.midi_monitor = QTableWidget()
        self.midi_monitor.setColumnCount(5)
        self.midi_monitor.setHorizontalHeaderLabels(["Time", "Type", "Channel", "Data", "Action"])
        self.midi_monitor.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.midi_monitor.setColumnWidth(0, 100)  # Time
        self.midi_monitor.setColumnWidth(1, 100)  # Type
        self.midi_monitor.setColumnWidth(2, 60)   # Channel
        self.midi_monitor.setColumnWidth(3, 100)  # Data
        self.midi_monitor.horizontalHeader().setStretchLastSection(True)  # Stretch Action column
        self.midi_monitor.cellDoubleClicked.connect(self.on_midi_monitor_click)  # Add double-click handler
        
        center_layout.addWidget(QLabel("MIDI Bindings"))
        center_layout.addWidget(self.bindings_table)
        center_layout.addWidget(QLabel("MIDI Monitor"))
        center_layout.addWidget(self.midi_monitor, 1)  # Give more space to the monitor
        
        self.splitter.addWidget(self.center_panel)
        
        # Right panel - Quick actions and presets
        self.right_panel = QWidget()
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.addWidget(QLabel("Quick Actions"))
        right_layout.addStretch()
        self.splitter.addWidget(self.right_panel)
        
        # Set initial sizes
        self.splitter.setSizes([200, 600, 200])
        
        # Add splitter to main layout
        main_layout.addWidget(self.splitter)
        
        # Setup toolbar
        self.setup_toolbar()
        
        # Setup status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # MIDI device status
        self.midi_status = QLabel("MIDI: Not connected")
        self.status_bar.addPermanentWidget(self.midi_status)
    
    def setup_toolbar(self):
        """Set up the main toolbar"""
        toolbar = self.addToolBar("Main Toolbar")
        toolbar.setObjectName("mainToolbar")  # Set object name to prevent warning
        toolbar.setIconSize(QSize(24, 24))
        
        # Profile actions
        self.profile_combo = QComboBox()
        self.profile_combo.setMinimumWidth(200)
        self.profile_combo.currentIndexChanged.connect(self.on_profile_changed)
        toolbar.addWidget(QLabel("Profile: "))
        toolbar.addWidget(self.profile_combo)
        
        # Profile management buttons
        self.new_profile_btn = QAction(self.style().standardIcon(QStyle.SP_FileIcon), "New Profile", self)
        self.new_profile_btn.triggered.connect(self.new_profile)
        toolbar.addAction(self.new_profile_btn)
        
        self.save_profile_btn = QAction(self.style().standardIcon(QStyle.SP_DialogSaveButton), "Save Profile", self)
        self.save_profile_btn.triggered.connect(self.save_current_profile)
        toolbar.addAction(self.save_profile_btn)
        
        toolbar.addSeparator()
        
        # MIDI device selection
        self.midi_combo = QComboBox()
        self.midi_combo.setMinimumWidth(250)
        toolbar.addWidget(QLabel("MIDI Device: "))
        toolbar.addWidget(self.midi_combo)
        
        refresh_action = QAction(self.style().standardIcon(QStyle.SP_BrowserReload), "Refresh", self)
        refresh_action.triggered.connect(self.refresh_midi_devices)
        toolbar.addAction(refresh_action)
        
        toolbar.addSeparator()
        
        # Binding actions
        self.add_binding_btn = QAction(self.style().standardIcon(QStyle.SP_FileDialogNewFolder), "Add Binding", self)
        self.add_binding_btn.triggered.connect(self.add_binding)
        toolbar.addAction(self.add_binding_btn)
        
        self.edit_binding_btn = QAction(self.style().standardIcon(QStyle.SP_FileDialogDetailedView), "Edit Binding", self)
        self.edit_binding_btn.triggered.connect(lambda: self.edit_binding())
        toolbar.addAction(self.edit_binding_btn)
        
        self.remove_binding_btn = QAction(self.style().standardIcon(QStyle.SP_TrashIcon), "Remove Binding", self)
        self.remove_binding_btn.triggered.connect(self.remove_binding)
        toolbar.addAction(self.remove_binding_btn)
        
        # Add a spacer
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        toolbar.addWidget(spacer)
        
        # Toggle monitor action
        self.toggle_monitor_action = QAction("Hide Monitor", self)
        self.toggle_monitor_action.setCheckable(True)
        self.toggle_monitor_action.setChecked(True)
        self.toggle_monitor_action.triggered.connect(self.toggle_midi_monitor)
        toolbar.addAction(self.toggle_monitor_action)
    
    def setup_connections(self):
        """Connect signals and slots"""
        # Connect UI elements
        self.profile_combo.currentIndexChanged.connect(self.on_profile_changed)
        self.midi_combo.currentIndexChanged.connect(self.midi_device_changed)
        
        # Connect MIDI handler signals
        self.midi_handler.message_received.connect(self.handle_midi_message)
        self.midi_handler.error_occurred.connect(self.show_error)
        
        # Make sure the connection is direct to ensure real-time updates
        self.midi_handler.message_received.connect(
            self.handle_midi_message, 
            Qt.ConnectionType.DirectConnection
        )
        
        # Connect table events
        self.bindings_table.itemDoubleClicked.connect(lambda item: self.edit_binding(item.row()))
        self.bindings_table.itemChanged.connect(self.on_binding_item_changed)
        
        # Disabled auto-cleanup timer as it was causing issues with MIDI messages
        # self.monitor_cleanup_timer = QTimer(self)
        # self.monitor_cleanup_timer.timeout.connect(self.cleanup_midi_monitor)
        # self.monitor_cleanup_timer.start(30000)  # Clean up every 30 seconds
    
    def new_profile(self):
        """Create a new profile"""
        name, ok = QInputDialog.getText(
            self, 
            "New Profile", 
            "Enter profile name:",
            QLineEdit.Normal,
            "New Profile"
        )
        
        if not ok or not name:
            return
            
        try:
            # Create new profile
            success = self.profile_manager.create_profile(name)
            if success:
                # Refresh profile list
                self.update_profile_list()
                # Select the new profile
                index = self.profile_combo.findText(name)
                if index >= 0:
                    self.profile_combo.setCurrentIndex(index)
                self.statusBar().showMessage(f"Created profile: {name}", 3000)
            else:
                QMessageBox.warning(self, "Warning", f"Profile '{name}' already exists.")
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to create profile: {str(e)}")
            self.statusBar().showMessage(f"Error creating profile: {str(e)}", 5000)
    
    def on_profile_changed(self, index):
        """Handle profile selection change"""
        if index < 0 or index >= self.profile_combo.count():
            return
            
        profile_name = self.profile_combo.currentText()
        if not profile_name:
            return
            
        try:
            # Save current profile if exists
            if hasattr(self, 'current_profile') and self.current_profile:
                self.save_current_profile()
                
            # Load the selected profile
            self.profile_manager.load_profile(profile_name)
            self.current_profile = profile_name
            
            # Update bindings table
            self.load_bindings()
            
            # Update status bar
            self.statusBar().showMessage(f"Loaded profile: {profile_name}", 3000)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load profile: {str(e)}")
            self.statusBar().showMessage(f"Error loading profile: {str(e)}", 5000)
    
    def save_current_profile(self):
        """Save the current profile with all its bindings"""
        if not hasattr(self, 'current_profile') or not self.current_profile:
            self.statusBar().showMessage("No active profile to save", 3000)
            return False
            
        try:
            # Save current bindings to the profile
            if not self.save_bindings():
                return False
            
            # Save the profile
            success = self.profile_manager.save_profile(self.current_profile)
            
            if success:
                self.statusBar().showMessage(f"Profile '{self.current_profile}' saved", 3000)
            else:
                self.statusBar().showMessage(f"Failed to save profile '{self.current_profile}'", 5000)
                
            return success
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save profile: {str(e)}")
            self.statusBar().showMessage(f"Error saving profile: {str(e)}", 5000)
            return False

    def load_default_profile(self):
        """Load the default profile or create one if none exists"""
        profiles = self.profile_manager.get_available_profiles()
        if profiles:
            # Load the first available profile
            if self.profile_manager.load_profile(profiles[0]):
                self.current_profile = profiles[0]
                self.update_profile_list()
                # Select the first profile in the combo box
                index = self.profile_combo.findText(profiles[0])
                if index >= 0:
                    self.profile_combo.setCurrentIndex(index)
        else:
            # Create a default profile if none exists
            default_name = "Default"
            if self.profile_manager.create_profile(default_name):
                self.current_profile = default_name
                self.update_profile_list()
                # Select the new profile in the combo box
                index = self.profile_combo.findText(default_name)
                if index >= 0:
                    self.profile_combo.setCurrentIndex(index)
    
    def update_profile_list(self):
        """Update the profile dropdown with available profiles"""
        current_profile = self.profile_combo.currentText() if hasattr(self, 'current_profile') else None
        
        self.profile_combo.clear()
        profiles = self.profile_manager.get_available_profiles()
        
        if not profiles:
            self.profile_combo.addItem("No profiles found")
            return
            
        self.profile_combo.addItems(profiles)
        
        # Restore the previously selected profile if it still exists
        if current_profile and current_profile in profiles:
            index = self.profile_combo.findText(current_profile)
            if index >= 0:
                self.profile_combo.setCurrentIndex(index)
    
    def load_bindings(self):
        """Load bindings from the current profile into the table"""
        if not hasattr(self, 'current_profile') or not self.current_profile:
            return
            
        try:
            # Clear existing bindings
            self.bindings_table.setRowCount(0)
            self.bindings = {}
            
            # Get the current profile object from the profile manager
            profile_name = self.current_profile
            if not self.profile_manager.load_profile(profile_name):
                QMessageBox.warning(self, "Error", f"Failed to load profile: {profile_name}")
                return
                
            # Get the actual profile object
            profile = self.profile_manager.current_profile
            if not profile or not hasattr(profile, 'bindings'):
                return
                
            # Add each binding to the table
            for binding_id, binding in profile.bindings.items():
                if isinstance(binding, dict):
                    # Ensure channel is set to 0 for all bindings
                    if 'midi_event' in binding and 'channel' in binding['midi_event']:
                        binding['midi_event']['channel'] = 0
                    # Convert dict to Binding object if needed
                    binding_obj = Binding.from_dict(binding)
                    self.add_binding_to_table(binding_id, binding_obj.to_dict())
                else:
                    binding_dict = binding.to_dict() if hasattr(binding, 'to_dict') else {}
                    if 'midi_event' in binding_dict and 'channel' in binding_dict['midi_event']:
                        binding_dict['midi_event']['channel'] = 0
                    self.add_binding_to_table(binding_id, binding_dict)
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load bindings: {str(e)}")
            import traceback
            traceback.print_exc()
    
    def add_binding_to_table(self, binding_id: str, binding: dict):
        """Add a single binding to the bindings table"""
        try:
            row = self.bindings_table.rowCount()
            self.bindings_table.insertRow(row)
            
            # Add binding data to the table
            self.bindings_table.setItem(row, 0, QTableWidgetItem(binding.get('name', 'Unnamed')))
            
            # Add MIDI event info
            midi_type = binding.get('midi_type', 'note_on')
            note = binding.get('note')
            channel = binding.get('channel', 1)
            midi_info = f"{midi_type.upper()}"
            if note is not None:
                midi_info += f" Note: {note}"
            midi_info += f" Ch: {channel}"
            self.bindings_table.setItem(row, 1, QTableWidgetItem(midi_info))
            
            # Add action info
            action_type = binding.get('action_type', '')
            if action_type == 'key_combination':
                key_sequence = binding.get('key_sequence', '')
                self.bindings_table.setItem(row, 2, QTableWidgetItem(f"Key: {key_sequence}"))
            else:
                self.bindings_table.setItem(row, 2, QTableWidgetItem(action_type.capitalize()))
                
            # Store the binding ID in the first column's data
            if item := self.bindings_table.item(row, 0):
                item.setData(Qt.UserRole, binding_id)
                
            print(f"Added binding to table: {binding_id} - {binding}")
            
        except Exception as e:
            print(f"Error adding binding to table: {e}")
        
        # Store the binding ID in the first column (hidden)
        item = QTableWidgetItem(binding_id)
        item.setData(Qt.UserRole, binding_id)  # Store ID as user data
        item.setFlags(item.flags() & ~Qt.ItemIsEditable)  # Make it read-only
        self.bindings_table.setItem(row, 0, item)
        
        # Add binding data to the table
        self.bindings_table.setItem(row, 1, QTableWidgetItem(binding.get('event', '')))
        self.bindings_table.setItem(row, 2, QTableWidgetItem(binding.get('action_type', '')))
        self.bindings_table.setItem(row, 3, QTableWidgetItem(str(binding.get('action', ''))))
        
        # Add enabled checkbox
        enabled_item = QTableWidgetItem()
        enabled_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
        enabled_item.setCheckState(Qt.Checked if binding.get('enabled', True) else Qt.Unchecked)
        self.bindings_table.setItem(row, 4, enabled_item)
        
        # Store the binding in our dictionary
        self.bindings[binding_id] = binding
    
    def refresh_midi_devices(self):
        """Refresh the list of available MIDI devices"""
        self.midi_combo.clear()
        devices = self.midi_handler.get_available_devices()
        
        if not devices:
            self.midi_combo.addItem("No MIDI devices found")
            self.midi_status.setText("MIDI: No devices found")
            return
        
        for device_id, device_name in devices:
            self.midi_combo.addItem(device_name, device_id)
        
        self.midi_status.setText(f"MIDI: {len(devices)} device(s) found")
    
    def toggle_midi_monitor(self, checked):
        """Toggle the MIDI monitor visibility"""
        self.midi_monitor.setVisible(checked)
        self.toggle_monitor_action.setText("Hide Monitor" if checked else "Show Monitor")
    
    def cleanup_midi_monitor(self):
        """Clean up old entries from the MIDI monitor"""
        max_rows = 1000  # Keep last 1000 entries
        if self.midi_monitor.rowCount() > max_rows:
            self.midi_monitor.setRowCount(0)  # Clear all entries for simplicity
            
    def on_binding_item_changed(self, item):
        """Handle changes to binding items in the table"""
        if not hasattr(self, 'current_profile') or not self.current_profile:
            return
            
        row = item.row()
        if row < 0 or row >= self.bindings_table.rowCount():
            return
            
        # Get the binding ID from the first column
        binding_id_item = self.bindings_table.item(row, 0)
        if not binding_id_item:
            return
            
        binding_id = binding_id_item.data(Qt.UserRole)
        if not binding_id or binding_id not in self.bindings:
            return
            
        # Update the binding data based on which column was changed
        col = item.column()
        if col == 4:  # Enabled checkbox
            self.bindings[binding_id]['enabled'] = (item.checkState() == Qt.Checked)
    
    def add_binding(self):
        """Open dialog to add a new binding"""
        from .binding_editor import BindingEditor
        
        dialog = BindingEditor(self)
        if dialog.exec() == QDialog.accepted:
            binding_data = dialog.get_binding_data()
            if binding_data:
                # Generate a unique ID for the binding
                import uuid
                binding_id = str(uuid.uuid4())
                
                # Add to current profile
                if hasattr(self, 'current_profile') and self.current_profile:
                    self.profile_manager.profiles[self.current_profile].bindings[binding_id] = binding_data
                    # Add to table
                    self.add_binding_to_table(binding_id, binding_data)
                    self.statusBar().showMessage("Binding added", 3000)
    
    def edit_binding(self, row=None):
        """Open dialog to edit an existing binding"""
        from .binding_editor import BindingEditor
        
        if row is None:
            # Get selected row if not provided
            selected = self.bindings_table.selectedItems()
            if not selected:
                QMessageBox.information(self, "No Selection", "Please select a binding to edit")
                return
            row = selected[0].row()
            
        # Get the binding ID from the first column
        binding_id_item = self.bindings_table.item(row, 0)
        if not binding_id_item:
            return
            
        binding_id = binding_id_item.data(Qt.UserRole)
        if not binding_id or binding_id not in self.bindings:
            return
            
        # Open the editor with the current binding data
        dialog = BindingEditor(self, self.bindings[binding_id])
        if dialog.exec() == QDialog.accepted:
            # Update the binding data
            self.bindings[binding_id].update(dialog.get_binding_data())
            
            # Update the table
            binding = self.bindings[binding_id]
            self.bindings_table.item(row, 1).setText(binding.get('event', ''))
            self.bindings_table.item(row, 2).setText(binding.get('action_type', ''))
            self.bindings_table.item(row, 3).setText(str(binding.get('action', '')))
            
            self.statusBar().showMessage("Binding updated", 3000)
    
    def remove_binding(self):
        """Remove the selected binding"""
        selected = self.bindings_table.selectedItems()
        if not selected:
            QMessageBox.information(self, "No Selection", "Please select a binding to remove")
            return
            
        row = selected[0].row()
        binding_id_item = self.bindings_table.item(row, 0)
        if not binding_id_item:
            return
            
        binding_id = binding_id_item.data(Qt.UserRole)
        if not binding_id:
            return
            
        # Confirm deletion
        reply = QMessageBox.question(
            self, 
            "Confirm Delete",
            "Are you sure you want to remove this binding?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Remove from profile
            if hasattr(self, 'current_profile') and self.current_profile:
                if binding_id in self.profile_manager.profiles[self.current_profile].bindings:
                    del self.profile_manager.profiles[self.current_profile].bindings[binding_id]
            
            # Remove from table
            self.bindings_table.removeRow(row)
            
            # Remove from bindings dict
            if binding_id in self.bindings:
                del self.bindings[binding_id]
                
            self.statusBar().showMessage("Binding removed", 3000)
    
    def save_bindings(self):
        """Save the current bindings to the profile"""
        if not hasattr(self, 'profile_manager') or not self.profile_manager or not hasattr(self.profile_manager, 'current_profile'):
            print("No profile manager or current profile found")
            return False
            
        try:
            # Get the current profile name
            if not hasattr(self, 'profile_combo') or not self.profile_combo:
                print("Profile combo not found")
                return False
                
            profile_name = self.profile_combo.currentText()
            if not profile_name:
                print("No profile name specified")
                return False
            
            # Make sure we have a valid bindings dictionary
            if not hasattr(self.profile_manager.current_profile, 'bindings'):
                print("No bindings dictionary found in profile")
                return False
                
            print(f"Saving profile '{profile_name}' with {len(self.profile_manager.current_profile.bindings)} bindings")
            # Add current bindings from the table
            for row in range(self.bindings_table.rowCount()):
                binding_id_item = self.bindings_table.item(row, 0)
                if not binding_id_item:
                    continue
                    
                binding_id = binding_id_item.data(Qt.UserRole)
                if binding_id and binding_id in self.bindings:
                    # Get the binding data
                    binding_data = self.bindings[binding_id]
                    
                    # If it's a Binding object, convert to dict
                    if hasattr(binding_data, 'to_dict'):
                        binding_data = binding_data.to_dict()
                    
                    # Add the binding to the profile
                    self.profile_manager.current_profile.bindings[binding_id] = binding_data
            
            # Save the profile
            return self.profile_manager.save_profile(profile_name)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save bindings: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    def show_error(self, error_message):
        """Display an error message to the user"""
        QMessageBox.critical(self, "Error", str(error_message))
        print(f"Error: {error_message}")
    
    def setup_system_tray(self):
        """Set up the system tray icon and menu"""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            print("System tray is not available")
            return
            
        # Create system tray icon
        self.tray_icon = QSystemTrayIcon(self)
        
        # Use window icon or fallback to a standard icon
        if not self.windowIcon().isNull():
            self.tray_icon.setIcon(self.windowIcon())
        else:
            # Fallback to a standard icon
            fallback_icon = self.style().standardIcon(QStyle.SP_ComputerIcon)
            self.tray_icon.setIcon(fallback_icon)
        
        # Create tray menu
        tray_menu = QMenu()
        
        show_action = QAction("Show", self)
        show_action.triggered.connect(self.show)
        tray_menu.addAction(show_action)
        
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.close)
        tray_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()
        
        # Show notification
        self.tray_icon.showMessage(
            "MIDI Mapper",
            "MIDI Mapper is running in the system tray",
            QSystemTrayIcon.Information,
            2000
        )
    
    def load_window_state(self):
        """Load window state and geometry from settings"""
        settings = QSettings("MIDIMapper", "MIDIMapperGUI")
        
        # Restore window geometry
        if settings.contains("geometry"):
            self.restoreGeometry(settings.value("geometry"))
        
        # Restore window state (maximized, etc.)
        if settings.contains("windowState"):
            self.restoreState(settings.value("windowState"))
        
        # Restore splitter state
        if settings.contains("splitterState"):
            self.splitter.restoreState(settings.value("splitterState"))
    
    def save_window_state(self):
        """Save window state and geometry to settings"""
        settings = QSettings("MIDIMapper", "MIDIMapperGUI")
        settings.setValue("geometry", self.saveGeometry())
        settings.setValue("windowState", self.saveState())
        if hasattr(self, 'splitter') and self.splitter:
            settings.setValue("splitterState", self.splitter.saveState())
    
    def closeEvent(self, event):
        """Handle window close event"""
        # Save window state
        self.save_window_state()
        
        # Save current profile
        if hasattr(self, 'current_profile') and self.current_profile:
            self.save_current_profile()
        
        # Clean up
        if hasattr(self, 'tray_icon'):
            self.tray_icon.hide()
            
        event.accept()
    
    def midi_device_changed(self, index):
        """Handle MIDI device selection change"""
        if self.midi_combo.currentData() is not None:
            device_id = self.midi_combo.currentData()
            self.midi_handler.connect_device(device_id)
        
        # Remove from bindings dict
        if binding_id in self.bindings:
            del self.bindings[binding_id]
            
        self.statusBar().showMessage("Binding removed", 3000)

    def save_bindings(self):
        """Save the current bindings to the profile"""
        if not hasattr(self, 'profile_manager') or not self.profile_manager or not hasattr(self.profile_manager, 'current_profile'):
            print("No profile manager or current profile found")
            return False
                
        try:
            # Get the current profile name
            if not hasattr(self, 'profile_combo') or not self.profile_combo:
                print("Profile combo not found")
                return False
                    
            profile_name = self.profile_combo.currentText()
            if not profile_name:
                print("No profile name specified")
                return False
                
            # Save the profile
            if not self.profile_manager.save_profile(profile_name):
                print("Failed to save profile")
                return False
                
            print(f"Successfully saved profile: {profile_name}")
            self.statusBar().showMessage(f"Profile '{profile_name}' saved", 3000)
            return True
            
        except Exception as e:
            error_msg = f"Error saving bindings: {e}"
            print(error_msg)
            self.statusBar().showMessage(error_msg, 5000)
            return False
        if not getattr(self, 'monitor_paused', False):
            self.midi_monitor.scrollToBottom()
        
    def process_bindings(self, message: Dict[str, Any]) -> str:
        """Process incoming MIDI message against active bindings."""
        if not message:
            return ""
            
        msg_type = message.get('type')
        channel = message.get('channel', 0)
        data1 = message.get('data1')
        data2 = message.get('data2', 0)
        
        # Skip if we don't have the required data
        if msg_type is None or data1 is None:
            print(f"Skipping message - missing type or data1: {message}")
            return ""
            
        print(f"Processing message - Type: {msg_type}, Channel: {channel}, Data1: {data1}, Data2: {data2}")
        
        # Check each binding for a match
        for binding_id, binding in self.bindings.items():
            try:
                if not binding.get('enabled', True):
                    continue
                    
                binding_name = binding.get('name', 'Unnamed')
                midi_event = binding.get('midi_event', {})
                binding_channel = midi_event.get('channel', 0)  # Default to channel 1 (0-based)
                
                print(f"  Checking binding '{binding_name}': Type: {midi_event.get('type')}, Channel: {binding_channel}, Data1: {midi_event.get('data1')}")
                
                # Skip if channels don't match
                if binding_channel != channel:
                    print(f"    Channel mismatch: binding={binding_channel}, message={channel}")
                    continue
                
                # Check if the message matches this binding
                if (midi_event.get('type') == msg_type and
                    midi_event.get('channel') == channel and
                    midi_event.get('data1') == data1):
                    
                    # For note_on, check velocity if needed
                    if msg_type == 'note_on' and 'data2' in midi_event:
                        if midi_event['data2'] != data2:
                            continue
                    
                    # We have a match - execute the action
                    action_type = binding.get('action_type')
                    action_data = binding.get('action_data', {})
                    
                    if action_type == 'key_combination':
                        keys = action_data.get('keys', '')
                        if keys:
                            # Use the keyboard library to simulate the key press
                            kb.press_and_release(keys)
                            return f"Pressed: {keys}"
                            
                    elif action_type == 'text':
                        text = action_data.get('text', '')
                        if text:
                            pyautogui.write(text, interval=0.01)
                            return f"Typed: {text[:20]}{'...' if len(text) > 20 else ''}"
                            
                    elif action_type == 'command':
                        command = action_data.get('command', '')
                        if command:
                            # Run the command in a subprocess
                            subprocess.Popen(command, shell=True)
                            return f"Ran: {command}"
                            
                    elif action_type == 'volume':
                        action = action_data.get('action', 'volume_up')
                        if action == 'volume_up':
                            pyautogui.press('volumeup')
                            return "Volume Up"
                        elif action == 'volume_down':
                            pyautogui.press('volumedown')
                            return "Volume Down"
                        elif action == 'mute':
                            pyautogui.press('volumemute')
                            return "Mute Toggle"
                            
                    elif action_type == 'media':
                        action = action_data.get('action', 'play_pause')
                        if action == 'play_pause':
                            pyautogui.press('playpause')
                            return "Play/Pause"
                        elif action == 'next_track':
                            pyautogui.press('nexttrack')
                            return "Next Track"
                        elif action == 'prev_track':
                            pyautogui.press('prevtrack')
                            return "Previous Track"
                            
                    elif action_type == 'mouse':
                        action = action_data.get('action', 'left_click')
                        if action == 'left_click':
                            pyautogui.click()
                            return "Left Click"
                        elif action == 'right_click':
                            pyautogui.rightClick()
                            return "Right Click"
                        elif action == 'middle_click':
                            pyautogui.middleClick()
                            return "Middle Click"
                        elif action == 'scroll_up':
                            pyautogui.scroll(1)
                            return "Scroll Up"
                        elif action == 'scroll_down':
                            pyautogui.scroll(-1)
                            return "Scroll Down"
            
            except Exception as e:
                print(f"Error processing binding {binding_id}: {e}")
                continue
        
        return ""  # No matching binding found
    
    def add_binding(self):
        """Add a new binding"""
        try:
            dialog = BindingEditor(self)
            result = dialog.exec()
            if result == QDialog.DialogCode.Accepted:
                # Get binding data from the dialog
                binding_data = dialog.get_binding_data()
                if not binding_data:
                    QMessageBox.warning(self, "Error", "No binding data returned from dialog")
                    return
                
                # Generate a new binding ID
                binding_id = f"binding_{len(self.profile_manager.current_profile.bindings) + 1}"
                
                print(f"Adding new binding: {binding_data}")
                
                # Create a proper Binding object if needed
                from dataclasses import asdict
                
                # If bindings are stored as dicts, just assign directly
                if hasattr(self.profile_manager.current_profile, 'bindings'):
                    self.profile_manager.current_profile.bindings[binding_id] = binding_data
                
                # Add to the table
                self.add_binding_to_table(binding_id, binding_data)
                
                # Save the profile
                if not self.save_bindings():
                    QMessageBox.warning(self, "Error", "Failed to save bindings to profile")
                else:
                    QMessageBox.information(self, "Success", "Binding added successfully")
                
        except Exception as e:
            print(f"Error in add_binding: {e}")
            QMessageBox.critical(self, "Error", f"Failed to add binding: {str(e)}")
        return False
    
    def midi_device_changed(self, index):
        """Handle MIDI device selection change"""
        if self.midi_combo.currentData() is not None:
            device_id = self.midi_combo.currentData()
            self.midi_handler.connect_device(device_id)
            self.statusBar().showMessage(f"Connected to {self.midi_combo.currentText()}", 3000)
    
    def on_midi_monitor_click(self, row, column):
        """Handle double-click on MIDI monitor to create a binding"""
        if not self.last_midi_message:
            return
            
        # Always use channel 0 for new bindings to match incoming messages
        channel = 0
            
        # Create a new binding with the last MIDI message
        binding = {
            'midi_event': {
                'type': self.last_midi_message.get('type'),
                'channel': channel,  # Force channel to 0 to match incoming messages
                'data1': self.last_midi_message.get('data1'),
                'data2': self.last_midi_message.get('data2', 127)  # Default to max velocity
            },
            'action_type': 'key_combination',  # Default action type
            'action_data': {},
            'name': f"Binding {time.strftime('%H%M%S')}",
            'enabled': True
        }
        
        print(f"Creating new binding: {binding}")  # Debug log
        
        # Open the binding editor
        editor = BindingEditor(binding, self)
        if editor.exec() == QDialog.Accepted:
            binding_data = editor.get_binding_data()
            if binding_data:
                self.add_binding_to_table(binding_data)
                self.save_bindings()
    
    @Slot(object)
    def handle_midi_message(self, message):
        """Handle incoming MIDI messages"""
        try:
            if not message:
                return
                
            # Skip if data1 is None or message type is not recognized
            if 'data1' not in message or 'type' not in message:
                print(f"Skipping invalid MIDI message: {message}")
                return
                
            # Only process note_on, note_off, and control_change messages
            msg_type = message.get('type')
            if msg_type not in ['note_on', 'note_off', 'control_change']:
                return
                
            # Get channel (convert to 0-based if needed)
            channel = message.get('channel', 0)
            if channel > 0:
                channel -= 1  # Convert 1-16 to 0-15 if needed
                
            data1 = message.get('data1')
            data2 = message.get('data2', 0)
            
            # Create a clean message dict for processing
            clean_message = {
                'type': msg_type,
                'channel': channel,
                'data1': data1,
                'data2': data2,
                'time': time.strftime('%H:%M:%S'),
                'data': f"{data1}, {data2}"
            }
            
            print(f"Processing MIDI message: {clean_message}")
            
            # Store the last message for click-to-bind
            self.last_midi_message = clean_message
            
            # Add to MIDI monitor
            row = self.midi_monitor.rowCount()
            self.midi_monitor.insertRow(row)
            
            # Create a more readable data string based on message type
            if msg_type == 'note_on' or msg_type == 'note_off':
                note_name = self.get_note_name(data1)
                data_str = f"{note_name} (Note {data1}), Velocity: {data2}"
            elif msg_type == 'control_change':
                data_str = f"CC {data1}, Value: {data2}"
            elif msg_type == 'pitch_bend':
                # Convert 14-bit value to -8192 to 8191 range
                value = (data1 | (data2 << 7)) - 8192
                data_str = f"Value: {value}"
            else:
                data_str = f"{data1}, {data2}"
            
            # Get current time with milliseconds
            timestamp = time.strftime("%H:%M:%S.", time.localtime()) + f"{int(time.time() * 1000) % 1000:03d}"
            
            # Add to MIDI monitor table
            self.midi_monitor.setItem(row, 0, QTableWidgetItem(timestamp))
            self.midi_monitor.setItem(row, 1, QTableWidgetItem(msg_type.upper()))
            self.midi_monitor.setItem(row, 2, QTableWidgetItem(str(channel)))
            self.midi_monitor.setItem(row, 3, QTableWidgetItem(data_str))
            
            # Process the MIDI message against bindings
            action_result = self.process_bindings(message)
            if action_result:
                self.midi_monitor.setItem(row, 4, QTableWidgetItem(action_result[:50]))  # Limit length of action result
            
            # Auto-scroll to bottom
            self.midi_monitor.scrollToBottom()
            
            # Limit the number of rows to prevent memory issues
            if self.midi_monitor.rowCount() > 1000:
                self.midi_monitor.removeRow(0)
                
            # Force update the UI to show the new message immediately
            QApplication.processEvents()
            
        except Exception as e:
            print(f"Error handling MIDI message: {e}")
            # Add error to monitor
            row = self.midi_monitor.rowCount()
            self.midi_monitor.insertRow(row)
            self.midi_monitor.setItem(row, 0, QTableWidgetItem(time.strftime("%H:%M:%S", time.localtime())))
            self.midi_monitor.setItem(row, 1, QTableWidgetItem("ERROR"))
            self.midi_monitor.setItem(row, 3, QTableWidgetItem(f"Error: {str(e)}"))
            self.midi_monitor.scrollToBottom()
    
    def update_binding_in_table(self, row: int, binding_data: Dict[str, Any]) -> None:
        """Update an existing binding in the table"""
        if 'id' not in binding_data:
            binding_data['id'] = f"binding_{int(time.time() * 1000)}"
        
        # Update the binding in our storage
        self.bindings[binding_data['id']] = binding_data
        
        # Update the table row
        self.update_binding_row(row, binding_data)
    
    def update_binding_row(self, row: int, binding_data: Dict[str, Any]) -> None:
        """Update a single row in the bindings table"""
        midi_event = binding_data.get('midi_event', {})
        action_data = binding_data.get('action_data', {})
        
        # MIDI Event Description
        event_type = midi_event.get('type', 'note_on')
        channel = midi_event.get('channel', 0) + 1  # Show 1-based channel to user
        data1 = midi_event.get('data1', 0)
        
        if event_type == 'note_on':
            note_name = self.get_note_name(data1)
            event_desc = f"Note {note_name} (Ch {channel})"
        elif event_type == 'control_change':
            event_desc = f"CC {data1} (Ch {channel})"
        else:
            event_desc = f"{event_type} {data1} (Ch {channel})"
        
        # Action Description
        action_type = binding_data.get('action_type', '')
        action_desc = self.get_action_description(action_type, action_data)
        
        # Update table items
        self.bindings_table.setItem(row, 0, QTableWidgetItem(event_desc))
        self.bindings_table.setItem(row, 1, QTableWidgetItem(self.format_action_type(action_type)))
        self.bindings_table.setItem(row, 2, QTableWidgetItem(action_desc))
        self.bindings_table.setItem(row, 3, QTableWidgetItem(binding_data.get('name', '')))
        
        # Add a checkbox for enabled/disabled
        enabled_item = QTableWidgetItem()
        enabled_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
        enabled_item.setCheckState(Qt.Checked if binding_data.get('enabled', True) else Qt.Unchecked)
        self.bindings_table.setItem(row, 4, enabled_item)
        
        # Store the binding ID in the first column's data
        self.bindings_table.item(row, 0).setData(Qt.UserRole, binding_data['id'])
    
    def get_note_name(self, note_num: int) -> str:
        """Convert MIDI note number to note name"""
        notes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        octave = (note_num // 12) - 1
        note_name = notes[note_num % 12]
        return f"{note_name}{octave}"
    
    def format_action_type(self, action_type: str) -> str:
        """Format action type for display"""
        return {
            'key_combination': 'Keyboard Shortcut',
            'text': 'Insert Text',
            'command': 'Run Command',
            'volume': 'Volume Control',
            'media': 'Media Control',
            'mouse': 'Mouse Action',
            'script': 'Python Script'
        }.get(action_type, action_type)
    
    def get_action_description(self, action_type: str, action_data: Dict[str, Any]) -> str:
        """Generate a human-readable description of an action"""
        if action_type == 'key_combination':
            return action_data.get('keys', 'No keys set')
        elif action_type == 'text':
            text = action_data.get('text', '')
            return f'"{text[:20]}{"..." if len(text) > 20 else ""}'
        elif action_type == 'command':
            return action_data.get('command', 'No command set')
        elif action_type == 'volume':
            action = action_data.get('action', 'volume_up')
            return action.replace('_', ' ').title()
        elif action_type == 'media':
            action = action_data.get('action', 'play_pause')
            return action.replace('_', ' ').title()
        elif action_type == 'mouse':
            action = action_data.get('action', 'left_click')
            return action.replace('_', ' ').title()
        elif action_type == 'script':
            return 'Python Script'
        return 'Unknown Action'
    
    def remove_binding(self):
        """Remove the selected binding"""
        selected = self.bindings_table.currentRow()
        if selected >= 0:
            # Get the binding ID from the first column's data
            item = self.bindings_table.item(selected, 0)
            if item:
                binding_id = item.data(Qt.UserRole)
                if binding_id in self.bindings:
                    del self.bindings[binding_id]
            
            self.bindings_table.removeRow(selected)
            
            # Save the current profile to update the bindings
            self.save_current_profile()
    
    def closeEvent(self, event):
        """Handle application close"""
        # Save window state and geometry
        self.save_window_state()
        
        # Save current profile if it exists
        if hasattr(self, 'current_profile') and self.current_profile:
            self.save_current_profile()
        
        # Clean up MIDI
        self.midi_handler.close()
        
        # Hide to tray if minimized to tray is enabled
        if hasattr(self, 'tray_icon') and self.tray_icon.isVisible():
            if hasattr(self, 'minimize_to_tray') and self.minimize_to_tray:
                self.hide()
                event.ignore()
                return
        
        # Otherwise, quit the application
        QApplication.quit()
        event.accept()
