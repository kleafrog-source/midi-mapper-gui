import pygame.midi
import time
import threading
from PySide6.QtCore import QObject, Signal, Slot
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict, Any

@dataclass
class MidiMessage:
    """Container for MIDI message data"""
    message_type: str  # 'note_on', 'note_off', 'control_change', etc.
    channel: int      # 0-15 (0-based)
    data1: int        # Note number or control number
    data2: int        # Velocity or control value
    timestamp: float  # Time when message was received
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for easy serialization"""
        return {
            'type': self.message_type,
            'channel': self.channel,
            'data1': self.data1,
            'data2': self.data2,
            'time': time.strftime('%H:%M:%S', time.localtime(self.timestamp)),
            'data': f"{self.data1}, {self.data2}"
        }

class MidiHandler(QObject):
    """Handles MIDI device communication"""
    
    # Signals
    message_received = Signal(dict)  # Emitted when a MIDI message is received
    device_connected = Signal(str)   # Emitted when a device is connected
    device_disconnected = Signal()   # Emitted when a device is disconnected
    error_occurred = Signal(str)     # Emitted when an error occurs
    connection_changed = Signal(bool, str)  # Added missing signal
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.device = None
        self.device_id = None
        self.running = False
        self.initialized = False
        
        # Initialize pygame.midi
        self.initialize_midi()
    
    def initialize_midi(self):
        """Initialize the MIDI system"""
        try:
            if not pygame.midi.get_init():
                pygame.midi.init()
            self.initialized = True
        except Exception as e:
            self.error_occurred.emit(f"Failed to initialize MIDI: {str(e)}")
            self.initialized = False
    
    def get_available_devices(self) -> List[Tuple[int, str]]:
        """Get list of available MIDI input devices"""
        if not self.initialized:
            self.initialize_midi()
            if not self.initialized:
                return []
        
        devices = []
        try:
            count = pygame.midi.get_count()
            for i in range(count):
                info = pygame.midi.get_device_info(i)
                if info is not None and info[2] == 1:  # Check if it's an input device
                    devices.append((i, info[1].decode('utf-8')))  # (device_id, device_name)
        except Exception as e:
            self.error_occurred.emit(f"Error getting MIDI devices: {str(e)}")
        
        return devices
    
    def connect_device(self, device_id: int) -> bool:
        """Connect to a MIDI input device"""
        try:
            # Disconnect from current device if any
            self.disconnect()
            
            # Initialize pygame.midi if not already done
            if not self.initialized:
                try:
                    pygame.midi.quit()
                except:
                    pass
                pygame.midi.init()
                self.initialized = True
            
            # Get device info
            try:
                device_info = pygame.midi.get_device_info(device_id)
                if not device_info:
                    error_msg = f"No device found with ID {device_id}"
                    self.error_occurred.emit(error_msg)
                    self.connection_changed.emit(False, error_msg)
                    return False
                    
                # Check if the device is an input device
                if not device_info[2]:  # is_input flag
                    error_msg = f"Device {device_id} is not an input device"
                    self.error_occurred.emit(error_msg)
                    self.connection_changed.emit(False, error_msg)
                    return False
                
                # Create a MIDI input
                try:
                    self.device = pygame.midi.Input(device_id)
                except Exception as e:
                    error_msg = f"Failed to open MIDI device {device_id}: {str(e)}"
                    self.error_occurred.emit(error_msg)
                    self.connection_changed.emit(False, error_msg)
                    return False
                    
                self.device_id = device_id
                self.device_name = device_info[1].decode('utf-8', errors='replace')
                
                # Start the MIDI reading thread
                self.running = True
                self.thread = threading.Thread(target=self._read_midi_messages, daemon=True)
                self.thread.start()
                
                self.connection_changed.emit(True, self.device_name)
                self.device_connected.emit(self.device_name)
                print(f"Successfully connected to: {self.device_name}")
                return True
                
            except Exception as e:
                error_msg = f"Failed to connect to device {device_id}: {str(e)}"
                self.error_occurred.emit(error_msg)
                self.connection_changed.emit(False, error_msg)
                return False
                
        except Exception as e:
            error_msg = f"Error connecting to device: {str(e)}"
            self.error_occurred.emit(error_msg)
            self.connection_changed.emit(False, error_msg)
            return False
    
    def _read_midi_messages(self):
        """Read MIDI messages in a loop (runs in a separate thread)"""
        print("MIDI message reading thread started")
        
        while self.running and self.device:
            try:
                # Check if there's data available
                if not self.device.poll():
                    time.sleep(0.001)  # Small sleep if no data
                    continue
                
                # Read MIDI data (non-blocking)
                while self.device and self.device.poll():
                    data = self.device.read(1)  # Read up to 1 event
                    if not data:
                        continue
                    
                    # Process the MIDI event
                    for event in data:
                        try:
                            # Print raw MIDI data for debugging
                            print(f"Raw MIDI event: {event}")
                            self._process_midi_event(event[0], event[1])
                        except Exception as e:
                            error_msg = f"Error processing MIDI event: {str(e)}"
                            print(error_msg)
                            self.error_occurred.emit(error_msg)
                
            except Exception as e:
                error_msg = f"Error in MIDI read loop: {str(e)}"
                print(error_msg)
                self.error_occurred.emit(error_msg)
                # Try to recover after an error
                time.sleep(1)
                
                # Attempt to reconnect if device is lost
                if hasattr(self, 'device_id') and self.device_id is not None:
                    print("Attempting to reconnect to MIDI device...")
                    self.connect_device(self.device_id)
                
        print("MIDI message reading thread stopped")
    
    def _process_midi_event(self, message, timestamp):
        """Process a raw MIDI event"""
        try:
            if not message or not isinstance(message, (list, tuple)) or len(message) < 1:
                print(f"Invalid MIDI message format: {message}")
                return
                
            status_byte = message[0]
            if not isinstance(status_byte, int):
                print(f"Invalid status byte: {status_byte}")
                return
                
            status = status_byte & 0xF0  # Strip channel bits
            channel = status_byte & 0x0F  # Get channel (0-15)
            
            # Debug log the raw message
            print(f"Raw MIDI event: {message}")
            
            midi_msg = None
            
            # Note Off event
            if status == 0x80:
                data1 = message[1] if len(message) > 1 else 0
                data2 = message[2] if len(message) > 2 else 0
                midi_msg = MidiMessage(
                    message_type='note_off',
                    channel=channel,
                    data1=data1,
                    data2=data2,
                    timestamp=timestamp
                )
            # Note On event
            elif status == 0x90:
                data1 = message[1] if len(message) > 1 else 0
                data2 = message[2] if len(message) > 2 else 0
                
                # Skip note on with velocity 0 (some devices send these as note off)
                if data2 == 0:
                    return
                    
                midi_msg = MidiMessage(
                    message_type='note_on',
                    channel=channel,
                    data1=data1,
                    data2=data2,
                    timestamp=timestamp
                )
            # Control Change
            elif status == 0xB0:
                control = message[1] if len(message) > 1 else 0
                value = message[2] if len(message) > 2 else 0
                
                # Skip control change messages with low values (likely initialization/status)
                if value < 10:
                    print(f"Skipping control change with low value: control={control}, value={value}")
                    return
                    
                # Skip specific control changes that might be causing issues
                if control in [121, 123, 124, 125, 126, 127]:  # Reset/All Notes Off controllers
                    print(f"Skipping system control change: control={control}, value={value}")
                    return
                    
                midi_msg = MidiMessage(
                    message_type='control_change',
                    channel=channel,
                    data1=control,
                    data2=value,
                    timestamp=timestamp
                )
            # Aftertouch (Channel Pressure)
            elif status == 0xD0:
                value = message[1] if len(message) > 1 else 0
                midi_msg = MidiMessage(
                    message_type='aftertouch',
                    channel=channel,
                    data1=value,
                    data2=0,
                    timestamp=timestamp
                )
            # Pitch Bend
            elif status == 0xE0:
                # Combine the two 7-bit values into a 14-bit value
                lsb = message[1] if len(message) > 1 else 0
                msb = message[2] if len(message) > 2 else 0
                midi_msg = MidiMessage(
                    message_type='pitch_bend',
                    channel=channel,
                    data1=lsb,  # LSB
                    data2=msb,  # MSB
                    timestamp=timestamp
                )
            else:
                print(f"Unhandled MIDI status: 0x{status:02X}")
            
            # Emit the message if it was successfully created
            if midi_msg:
                msg_dict = midi_msg.to_dict()
                print(f"Emitting MIDI message: {msg_dict}")
                self.message_received.emit(msg_dict)
                
        except Exception as e:
            error_msg = f"Error processing MIDI event: {str(e)}\nMessage: {message}\nType: {type(message)}"
            print(error_msg)
            self.error_occurred.emit(error_msg)
    
    def disconnect(self):
        """Disconnect from the current MIDI device"""
        self.running = False
        
        if self.device:
            try:
                self.device.close()
                self.device_disconnected.emit()
            except Exception as e:
                self.error_occurred.emit(f"Error disconnecting device: {str(e)}")
            finally:
                self.device = None
                self.device_id = None
    
    def close(self):
        """Clean up resources"""
        self.disconnect()
        if pygame.midi.get_init():
            try:
                pygame.midi.quit()
            except Exception as e:
                self.error_occurred.emit(f"Error quitting MIDI: {str(e)}")
    
    def __del__(self):
        """Destructor to ensure proper cleanup"""
        self.close()
