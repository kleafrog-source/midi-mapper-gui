import json
import os
import appdirs
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict, field
from PySide6.QtCore import QObject, Signal

@dataclass
class Binding:
    """Represents a single MIDI binding"""
    id: str
    name: str
    enabled: bool = True
    midi_event: Dict[str, Any] = field(default_factory=dict)
    action_type: str = "key_combination"  # key_combination, text, command, etc.
    action_data: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert binding to dictionary for serialization"""
        return {
            'id': self.id,
            'name': self.name,
            'enabled': self.enabled,
            'midi_event': self.midi_event,
            'action_type': self.action_type,
            'action_data': self.action_data
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Binding':
        """Create a Binding from a dictionary"""
        return cls(
            id=data.get('id', ''),
            name=data.get('name', 'Unnamed Binding'),
            enabled=data.get('enabled', True),
            midi_event=data.get('midi_event', {}),
            action_type=data.get('action_type', 'key_combination'),
            action_data=data.get('action_data', {})
        )

class Profile:
    """Represents a profile containing multiple MIDI bindings"""
    def __init__(self, name: str = "New Profile"):
        self.name = name
        self.bindings: Dict[str, Binding] = {}
        self.metadata: Dict[str, Any] = {
            'version': '1.0',
            'created_at': '',
            'updated_at': ''
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert profile to a dictionary"""
        return {
            'name': self.name,
            'bindings': {bid: binding.to_dict() for bid, binding in self.bindings.items()},
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Profile':
        """Create a profile from a dictionary"""
        profile = cls(name=data.get('name', 'New Profile'))
        # Convert raw binding dicts to Binding objects
        if 'bindings' in data:
            for bid, binding_data in data['bindings'].items():
                if isinstance(binding_data, dict):
                    profile.bindings[bid] = Binding.from_dict(binding_data)
        profile.metadata = data.get('metadata', {
            'version': '1.0',
            'created_at': '',
            'updated_at': ''
        })
        return profile

class ProfileManager(QObject):
    """Manages MIDI mapping profiles"""
    
    # Signals
    profile_loaded = Signal(str)      # Emitted when a profile is loaded
    profile_saved = Signal(str)       # Emitted when a profile is saved
    profile_created = Signal(str)     # Emitted when a new profile is created
    profile_deleted = Signal(str)     # Emitted when a profile is deleted
    error_occurred = Signal(str)      # Emitted when an error occurs
    
    def __init__(self, profiles_dir: str = None):
        super().__init__()
        
        # Set up profiles directory
        if profiles_dir is None:
            # Use local saved-profiles directory in the app folder
            self.profiles_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'saved-profiles')
        else:
            self.profiles_dir = profiles_dir
        
        # Create profiles directory if it doesn't exist
        os.makedirs(self.profiles_dir, exist_ok=True)
        
        # Current profile
        self.current_profile: Optional[Profile] = None
        self.profiles: Dict[str, str] = {}  # name -> filepath
        
        # Scan for existing profiles
        self.scan_profiles()
        
        # Create default profile if none exists
        if not self.get_available_profiles():
            self.create_profile("Default")
    
    def scan_profiles(self) -> None:
        """Scan the profiles directory for profile files"""
        self.profiles.clear()
        
        try:
            for filename in os.listdir(self.profiles_dir):
                if filename.endswith('.json'):
                    filepath = os.path.join(self.profiles_dir, filename)
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                            profile_name = data.get('name', os.path.splitext(filename)[0])
                            self.profiles[profile_name] = filepath
                    except (json.JSONDecodeError, IOError) as e:
                        self.error_occurred.emit(f"Error reading profile {filename}: {str(e)}")
                        continue
        except OSError as e:
            self.error_occurred.emit(f"Error scanning profiles directory: {str(e)}")
    
    def create_profile(self, name: str) -> bool:
        """Create a new profile with the given name"""
        if not name:
            self.error_occurred.emit("Profile name cannot be empty")
            return False
        
        # Check if a profile with this name already exists
        if name in self.profiles:
            self.error_occurred.emit(f"A profile named '{name}' already exists")
            return False
        
        # Create a new profile
        self.current_profile = Profile(name=name)
        
        # Save the new profile
        success = self.save_profile()
        if success:
            self.profile_created.emit(name)
        
        return success
    
    def load_profile(self, name: str) -> bool:
        """Load a profile by name"""
        if name not in self.profiles:
            self.error_occurred.emit(f"Profile '{name}' not found")
            return False
        
        filepath = self.profiles[name]
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.current_profile = Profile.from_dict(data)
                self.profile_loaded.emit(name)
                return True
        except (IOError, json.JSONDecodeError) as e:
            self.error_occurred.emit(f"Error loading profile '{name}': {str(e)}")
            return False
    
    def save_profile(self, name: str = None) -> bool:
        """Save the current profile"""
        if self.current_profile is None:
            self.error_occurred.emit("No profile is currently loaded")
            return False
        
        try:
            # Update profile name if a new one is provided
            if name is not None and name != self.current_profile.name:
                # Check if the new name is already taken
                if name in self.profiles and self.profiles[name] != self.get_current_profile_path():
                    self.error_occurred.emit(f"A profile named '{name}' already exists")
                    return False
                
                # Remove the old profile file if renaming
                old_path = self.get_current_profile_path()
                if os.path.exists(old_path):
                    try:
                        os.remove(old_path)
                    except OSError as e:
                        print(f"Warning: Could not remove old profile file: {e}")
            
            # If we're not renaming, use the current profile's name
            if name is None:
                name = self.current_profile.name
            
            # Prepare profile data for saving
            profile_data = {
                'name': name,
                'bindings': {},
                'metadata': getattr(self.current_profile, 'metadata', {
                    'version': '1.0',
                    'created_at': '',
                    'updated_at': ''
                })
            }
            
            # Handle both dictionary and object bindings
            if hasattr(self.current_profile, 'bindings'):
                for bid, binding in self.current_profile.bindings.items():
                    if hasattr(binding, 'to_dict'):
                        # It's a Binding object
                        profile_data['bindings'][bid] = binding.to_dict()
                    elif isinstance(binding, dict):
                        # It's already a dictionary
                        profile_data['bindings'][bid] = binding
            
            # Save the profile
            profile_path = os.path.join(self.profiles_dir, f"{name}.json")
            with open(profile_path, 'w', encoding='utf-8') as f:
                json.dump(profile_data, f, indent=2, ensure_ascii=False)
            
            # Update the current profile's name if it was changed
            self.current_profile.name = name
            
            # Update the profiles dictionary
            self.profiles[name] = profile_path
            
            print(f"Successfully saved profile to {profile_path}")
            self.profile_saved.emit(name)
            return True
            
        except Exception as e:
            error_msg = f"Failed to save profile: {str(e)}"
            print(error_msg)
            import traceback
            traceback.print_exc()
            self.error_occurred.emit(error_msg)
            return False
    
    def delete_profile(self, name: str) -> bool:
        """Delete a profile by name"""
        if name not in self.profiles:
            self.error_occurred.emit(f"Profile '{name}' not found")
            return False
        
        filepath = self.profiles[name]
        
        # Don't delete the currently loaded profile
        if self.current_profile and self.current_profile.name == name:
            self.error_occurred.emit("Cannot delete the currently loaded profile")
            return False
        
        try:
            os.remove(filepath)
            del self.profiles[name]
            self.profile_deleted.emit(name)
            return True
        except OSError as e:
            self.error_occurred.emit(f"Error deleting profile '{name}': {str(e)}")
            return False
    
    def get_current_profile_path(self) -> str:
        """Get the file path for the current profile"""
        if self.current_profile is None:
            return ""
        
        # Create a filesystem-safe name
        safe_name = "".join(c if c.isalnum() or c in ' _-' else '_' for c in self.current_profile.name)
        safe_name = safe_name.strip().replace(' ', '_')
        
        return os.path.join(self.profiles_dir, f"{safe_name}.json")
    
    def get_available_profiles(self) -> List[str]:
        """Get a list of available profile names"""
        return list(self.profiles.keys())
    
    def get_current_profile_name(self) -> str:
        """Get the name of the current profile"""
        return self.current_profile.name if self.current_profile else ""
