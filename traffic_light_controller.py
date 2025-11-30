"""
Intelligent Traffic Light Controller Simulation System
======================================================
A complete software-based traffic light simulation using Python and Tkinter.
This system implements a Finite State Machine (FSM) to control traffic lights
at a road junction with North-South and East-West directions.

Author: Traffic Control System Team
Date: November 30, 2025
Version: 1.0

Features:
- Multi-directional traffic light control (NS and EW)
- Finite State Machine implementation
- Pedestrian crossing mode
- Emergency vehicle priority mode
- Rush hour dynamic timing
- Real-time GUI visualization
- State logging and analytics
"""

import tkinter as tk
from tkinter import ttk, messagebox
from enum import Enum
from datetime import datetime
import json
import os


class TrafficState(Enum):
    """
    Enumeration of all possible states in the Traffic Light FSM.
    Each state represents a specific configuration of traffic lights.
    """
    NS_GREEN_EW_RED = "NS_GREEN_EW_RED"           # North-South goes, East-West stops
    NS_YELLOW_EW_RED = "NS_YELLOW_EW_RED"         # North-South caution, East-West stops
    NS_RED_EW_GREEN = "NS_RED_EW_GREEN"           # North-South stops, East-West goes
    NS_RED_EW_YELLOW = "NS_RED_EW_YELLOW"         # North-South stops, East-West caution
    PEDESTRIAN_CROSSING = "PEDESTRIAN_CROSSING"   # All vehicles stop, pedestrians cross
    EMERGENCY_MODE = "EMERGENCY_MODE"             # Emergency vehicle priority (all yellow blink)


class TimingMode(Enum):
    """
    Timing modes for different traffic conditions.
    """
    NORMAL = "Normal"           # Standard timing for regular traffic
    RUSH_HOUR = "Rush Hour"     # Extended timing for heavy traffic


class TrafficLightFSM:
    """
    Finite State Machine controller for traffic light logic.
    Manages state transitions, timing, and special modes.
    """
    
    def __init__(self):
        """Initialize the FSM with default state and timing configurations."""
        # Current state of the traffic system
        self.current_state = TrafficState.NS_GREEN_EW_RED
        self.previous_state = None  # Used for returning from special modes
        
        # Timing configurations (in seconds)
        self.timing_configs = {
            TimingMode.NORMAL: {
                'green_time': 10,      # Green light duration
                'yellow_time': 3,      # Yellow light duration (caution)
                'pedestrian_time': 8   # Pedestrian crossing duration
            },
            TimingMode.RUSH_HOUR: {
                'green_time_ns': 15,   # NS gets longer green in rush hour
                'green_time_ew': 7,    # EW gets shorter green in rush hour
                'yellow_time': 3,
                'pedestrian_time': 10
            }
        }
        
        # Current timing mode
        self.timing_mode = TimingMode.NORMAL
        
        # State transition table (defines legal transitions)
        self.transition_table = {
            TrafficState.NS_GREEN_EW_RED: TrafficState.NS_YELLOW_EW_RED,
            TrafficState.NS_YELLOW_EW_RED: TrafficState.NS_RED_EW_GREEN,
            TrafficState.NS_RED_EW_GREEN: TrafficState.NS_RED_EW_YELLOW,
            TrafficState.NS_RED_EW_YELLOW: TrafficState.NS_GREEN_EW_RED,
        }
        
        # Special mode flags
        self.emergency_mode_active = False
        self.pedestrian_request_pending = False
        
        # State history for logging
        self.state_history = []
        self.transition_count = 0
        
    def get_current_duration(self):
        """
        Calculate the duration for the current state based on timing mode.
        Returns the time in seconds that the current state should last.
        """
        if self.current_state == TrafficState.PEDESTRIAN_CROSSING:
            if self.timing_mode == TimingMode.NORMAL:
                return self.timing_configs[TimingMode.NORMAL]['pedestrian_time']
            else:
                return self.timing_configs[TimingMode.RUSH_HOUR]['pedestrian_time']
        
        # For yellow lights, always use the same duration
        if self.current_state in [TrafficState.NS_YELLOW_EW_RED, TrafficState.NS_RED_EW_YELLOW]:
            return self.timing_configs[TimingMode.NORMAL]['yellow_time']
        
        # For green lights, check timing mode
        if self.timing_mode == TimingMode.NORMAL:
            return self.timing_configs[TimingMode.NORMAL]['green_time']
        else:  # Rush hour mode
            if self.current_state == TrafficState.NS_GREEN_EW_RED:
                return self.timing_configs[TimingMode.RUSH_HOUR]['green_time_ns']
            elif self.current_state == TrafficState.NS_RED_EW_GREEN:
                return self.timing_configs[TimingMode.RUSH_HOUR]['green_time_ew']
        
        return 10  # Default fallback
    
    def transition_to_next_state(self):
        """
        Execute state transition to the next logical state.
        Returns the new state after transition.
        """
        # Handle pedestrian crossing completion
        if self.current_state == TrafficState.PEDESTRIAN_CROSSING:
            self.current_state = self.previous_state if self.previous_state else TrafficState.NS_GREEN_EW_RED
            self.previous_state = None
            self.log_transition("Pedestrian crossing completed")
            return self.current_state
        
        # Normal state transitions
        if self.current_state in self.transition_table:
            old_state = self.current_state
            self.current_state = self.transition_table[self.current_state]
            self.transition_count += 1
            self.log_transition(f"{old_state.value} -> {self.current_state.value}")
            
            # Check if pedestrian request is pending after yellow light
            if self.pedestrian_request_pending and self.current_state in [TrafficState.NS_RED_EW_GREEN, TrafficState.NS_GREEN_EW_RED]:
                self.activate_pedestrian_mode()
        
        return self.current_state
    
    def activate_pedestrian_mode(self):
        """
        Safely transition to pedestrian crossing mode.
        Saves current state to return to after pedestrian crossing.
        """
        if self.current_state != TrafficState.PEDESTRIAN_CROSSING:
            self.previous_state = self.current_state
            self.current_state = TrafficState.PEDESTRIAN_CROSSING
            self.pedestrian_request_pending = False
            self.log_transition("Pedestrian mode activated")
    
    def request_pedestrian_crossing(self):
        """
        Handle pedestrian crossing button press.
        Sets a flag to activate pedestrian mode at the next safe opportunity.
        """
        if not self.emergency_mode_active:
            # If currently in a green or red state, wait for next transition
            if self.current_state in [TrafficState.NS_GREEN_EW_RED, TrafficState.NS_RED_EW_GREEN]:
                self.pedestrian_request_pending = True
                return "Pedestrian request registered - will activate after current cycle"
            # If in yellow state, activate after transition to red
            elif self.current_state in [TrafficState.NS_YELLOW_EW_RED, TrafficState.NS_RED_EW_YELLOW]:
                self.pedestrian_request_pending = True
                return "Pedestrian request registered"
            else:
                self.activate_pedestrian_mode()
                return "Pedestrian mode activated"
        else:
            return "Cannot activate pedestrian mode during emergency"
    
    def toggle_emergency_mode(self):
        """
        Toggle emergency mode ON/OFF.
        Emergency mode makes all lights blink yellow for caution.
        """
        self.emergency_mode_active = not self.emergency_mode_active
        
        if self.emergency_mode_active:
            # Save current state to restore later
            if self.current_state != TrafficState.EMERGENCY_MODE:
                self.previous_state = self.current_state
            self.current_state = TrafficState.EMERGENCY_MODE
            self.log_transition("Emergency mode activated")
            return True
        else:
            # Return to normal operation
            self.current_state = self.previous_state if self.previous_state else TrafficState.NS_GREEN_EW_RED
            self.previous_state = None
            self.log_transition("Emergency mode deactivated")
            return False
    
    def set_timing_mode(self, mode):
        """
        Change timing mode (Normal or Rush Hour).
        Args:
            mode: TimingMode enum value
        """
        self.timing_mode = mode
        self.log_transition(f"Timing mode changed to {mode.value}")
    
    def log_transition(self, message):
        """
        Log state transitions with timestamp for analytics.
        Args:
            message: Description of the transition
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = {
            'timestamp': timestamp,
            'message': message,
            'state': self.current_state.value
        }
        self.state_history.append(log_entry)
        
        # Keep only last 100 entries to prevent memory overflow
        if len(self.state_history) > 100:
            self.state_history.pop(0)
    
    def get_light_colors(self):
        """
        Get the current color configuration for all traffic lights.
        Returns a dictionary with NS and EW directions and their RGB values.
        """
        colors = {
            'ns_red': False,
            'ns_yellow': False,
            'ns_green': False,
            'ew_red': False,
            'ew_yellow': False,
            'ew_green': False,
            'pedestrian': False
        }
        
        if self.current_state == TrafficState.NS_GREEN_EW_RED:
            colors['ns_green'] = True
            colors['ew_red'] = True
        elif self.current_state == TrafficState.NS_YELLOW_EW_RED:
            colors['ns_yellow'] = True
            colors['ew_red'] = True
        elif self.current_state == TrafficState.NS_RED_EW_GREEN:
            colors['ns_red'] = True
            colors['ew_green'] = True
        elif self.current_state == TrafficState.NS_RED_EW_YELLOW:
            colors['ns_red'] = True
            colors['ew_yellow'] = True
        elif self.current_state == TrafficState.PEDESTRIAN_CROSSING:
            colors['ns_red'] = True
            colors['ew_red'] = True
            colors['pedestrian'] = True
        elif self.current_state == TrafficState.EMERGENCY_MODE:
            # Emergency mode - will be handled with blinking logic in GUI
            pass
        
        return colors
    
    def save_logs(self, filepath):
        """
        Save state transition logs to a JSON file.
        Args:
            filepath: Path to save the log file
        """
        try:
            with open(filepath, 'w') as f:
                json.dump({
                    'total_transitions': self.transition_count,
                    'current_state': self.current_state.value,
                    'timing_mode': self.timing_mode.value,
                    'history': self.state_history
                }, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving logs: {e}")
            return False


class TrafficLightGUI:
    """
    Graphical User Interface for Traffic Light Simulation.
    Uses Tkinter to create an interactive visualization.
    """
    
    def __init__(self, root):
        """
        Initialize the GUI with all components.
        Args:
            root: Tkinter root window
        """
        self.root = root
        self.root.title("Intelligent Traffic Light Controller Simulation System")
        self.root.minsize(900, 700)
        self.root.geometry("900x700")
        self.root.resizable(True, True)

        # Create FSM controller
        self.fsm = TrafficLightFSM()

        # Simulation control variables
        self.is_running = False
        self.timer_id = None
        self.blink_state = False
        self.blink_timer_id = None

        # Build GUI components with grid layout for guaranteed visibility
        self.setup_grid_gui()

        # Update initial display
        self.update_lights()
        self.update_status_display()

    def setup_grid_gui(self):
        """Create all GUI components using a two-column grid: controls left, signal center, logs right."""
        self.root.grid_rowconfigure(0, weight=0)
        self.root.grid_rowconfigure(1, weight=1)
        # Make center column (signals) much larger than sides
        self.root.grid_columnconfigure(0, weight=1, minsize=220)   # Controls (small)
        self.root.grid_columnconfigure(1, weight=5, minsize=500)   # Signals (large)
        self.root.grid_columnconfigure(2, weight=1, minsize=320)   # Logs (small)

        # Title (spans all columns)
        title_label = tk.Label(
            self.root,
            text="Intelligent Traffic Light Controller",
            font=("Arial", 24, "bold"),
            bg="#2C3E50",
            fg="#ECF0F1"
        )
        title_label.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(10, 0))

        # Controls (left)
        control_frame = tk.Frame(self.root, bg="#2C3E50")
        control_frame.grid(row=1, column=0, sticky="nsw", padx=(20,10), pady=10)
        control_frame.grid_propagate(False)
        self.create_control_panel(control_frame)

        # Signal (center, vertically centered)
        center_frame = tk.Frame(self.root, bg="#34495E", relief=tk.RIDGE, bd=3)
        center_frame.grid(row=1, column=1, sticky="nsew", padx=10, pady=10)
        center_frame.grid_propagate(False)
        center_frame.grid_rowconfigure(0, weight=1)
        center_frame.grid_rowconfigure(1, weight=0)
        center_frame.grid_rowconfigure(2, weight=1)
        center_frame.grid_columnconfigure(0, weight=1)
        # Place signal in row 1 for vertical centering
        self.create_traffic_lights(center_frame)

        # Logs/Status (right)
        status_frame = tk.Frame(self.root, bg="#34495E", relief=tk.RIDGE, bd=2)
        status_frame.grid(row=1, column=2, sticky="nse", padx=(10,20), pady=10)
        status_frame.grid_propagate(False)
        self.create_status_display(status_frame)
    
    # (setup_gui is now replaced by setup_grid_gui)
    
    def create_traffic_lights(self, parent):
        """
        Create visual representation of traffic lights for both directions, centered vertically.
        Args:
            parent: Parent frame to contain the lights
        """
        # Center everything in a vertical frame
        vframe = tk.Frame(parent, bg="#34495E")
        vframe.grid(row=1, column=0, sticky="nsew")
        vframe.grid_rowconfigure(0, weight=0)
        vframe.grid_rowconfigure(1, weight=0)
        vframe.grid_rowconfigure(2, weight=0)
        vframe.grid_rowconfigure(3, weight=0)
        vframe.grid_rowconfigure(4, weight=0)
        vframe.grid_columnconfigure(0, weight=1)

        # North-South Direction label
        ns_label = tk.Label(
            vframe,
            text="NORTH - SOUTH",
            font=("Arial", 16, "bold"),
            bg="#34495E",
            fg="#ECF0F1"
        )
        ns_label.grid(row=0, column=0, pady=(0, 10))

        # NS Traffic light housing
        ns_light_frame = tk.Frame(vframe, bg="#1C1C1C", relief=tk.RAISED, bd=5, width=120, height=320)
        ns_light_frame.grid(row=1, column=0, pady=0)
        ns_light_frame.grid_propagate(False)

        # NS Red light
        self.ns_red = tk.Canvas(ns_light_frame, width=80, height=80, bg="#1C1C1C", highlightthickness=0)
        self.ns_red.pack(pady=10)
        self.ns_red_circle = self.ns_red.create_oval(10, 10, 70, 70, fill="#400000", outline="#666")

        # NS Yellow light
        self.ns_yellow = tk.Canvas(ns_light_frame, width=80, height=80, bg="#1C1C1C", highlightthickness=0)
        self.ns_yellow.pack(pady=10)
        self.ns_yellow_circle = self.ns_yellow.create_oval(10, 10, 70, 70, fill="#404000", outline="#666")

        # NS Green light
        self.ns_green = tk.Canvas(ns_light_frame, width=80, height=80, bg="#1C1C1C", highlightthickness=0)
        self.ns_green.pack(pady=10)
        self.ns_green_circle = self.ns_green.create_oval(10, 10, 70, 70, fill="#004000", outline="#666")

        # Spacer between NS and EW
        spacer = tk.Frame(vframe, height=20, bg="#34495E")
        spacer.grid(row=2, column=0)

        # East-West Direction label
        ew_label = tk.Label(
            vframe,
            text="EAST - WEST",
            font=("Arial", 16, "bold"),
            bg="#34495E",
            fg="#ECF0F1"
        )
        ew_label.grid(row=3, column=0, pady=(0, 10))

        # EW Traffic light housing
        ew_light_frame = tk.Frame(vframe, bg="#1C1C1C", relief=tk.RAISED, bd=5, width=120, height=320)
        ew_light_frame.grid(row=4, column=0, pady=0)
        ew_light_frame.grid_propagate(False)

        # EW Red light
        self.ew_red = tk.Canvas(ew_light_frame, width=80, height=80, bg="#1C1C1C", highlightthickness=0)
        self.ew_red.pack(pady=10)
        self.ew_red_circle = self.ew_red.create_oval(10, 10, 70, 70, fill="#400000", outline="#666")

        # EW Yellow light
        self.ew_yellow = tk.Canvas(ew_light_frame, width=80, height=80, bg="#1C1C1C", highlightthickness=0)
        self.ew_yellow.pack(pady=10)
        self.ew_yellow_circle = self.ew_yellow.create_oval(10, 10, 70, 70, fill="#404000", outline="#666")

        # EW Green light
        self.ew_green = tk.Canvas(ew_light_frame, width=80, height=80, bg="#1C1C1C", highlightthickness=0)
        self.ew_green.pack(pady=10)
        self.ew_green_circle = self.ew_green.create_oval(10, 10, 70, 70, fill="#004000", outline="#666")

        # Pedestrian indicator and label, centered below the signals
        ped_frame = tk.Frame(vframe, bg="#34495E")
        ped_frame.grid(row=5, column=0, pady=(20, 0))
        ped_label = tk.Label(
            ped_frame,
            text="PEDESTRIAN CROSSING",
            font=("Arial", 14, "bold"),
            bg="#34495E",
            fg="#ECF0F1"
        )
        ped_label.pack()
        self.pedestrian_indicator = tk.Label(
            ped_frame,
            text="WAIT",
            font=("Arial", 20, "bold"),
            bg="#8B0000",
            fg="white",
            width=10,
            relief=tk.RAISED,
            bd=3
        )
        self.pedestrian_indicator.pack(pady=10)
    
    def create_control_panel(self, parent):
        """
        Create control buttons and mode selectors.
        Args:
            parent: Parent frame to contain controls
        """
        # Main controls
        main_controls = tk.Frame(parent, bg="#2C3E50")
        main_controls.pack(pady=5)
        
        # Start button
        self.start_button = tk.Button(
            main_controls,
            text="▶ START",
            font=("Arial", 12, "bold"),
            bg="#27AE60",
            fg="white",
            width=12,
            height=2,
            command=self.start_simulation,
            relief=tk.RAISED,
            bd=3
        )
        self.start_button.grid(row=0, column=0, padx=5)
        
        # Stop button
        self.stop_button = tk.Button(
            main_controls,
            text="■ STOP",
            font=("Arial", 12, "bold"),
            bg="#E74C3C",
            fg="white",
            width=12,
            height=2,
            command=self.stop_simulation,
            state=tk.DISABLED,
            relief=tk.RAISED,
            bd=3
        )
        self.stop_button.grid(row=0, column=1, padx=5)
        
        # Reset button
        reset_button = tk.Button(
            main_controls,
            text="↻ RESET",
            font=("Arial", 12, "bold"),
            bg="#95A5A6",
            fg="white",
            width=12,
            height=2,
            command=self.reset_simulation,
            relief=tk.RAISED,
            bd=3
        )
        reset_button.grid(row=0, column=2, padx=5)
        
        # Special mode controls
        special_controls = tk.Frame(parent, bg="#2C3E50")
        special_controls.pack(pady=10)
        
        # Pedestrian button
        self.ped_button = tk.Button(
            special_controls,
            text="🚶 PEDESTRIAN CROSSING",
            font=("Arial", 11, "bold"),
            bg="#3498DB",
            fg="white",
            width=20,
            height=2,
            command=self.request_pedestrian_crossing,
            relief=tk.RAISED,
            bd=3
        )
        self.ped_button.grid(row=0, column=0, padx=5)
        
        # Emergency button
        self.emergency_button = tk.Button(
            special_controls,
            text="🚨 EMERGENCY MODE: OFF",
            font=("Arial", 11, "bold"),
            bg="#E67E22",
            fg="white",
            width=25,
            height=2,
            command=self.toggle_emergency,
            relief=tk.RAISED,
            bd=3
        )
        self.emergency_button.grid(row=0, column=1, padx=5)
        
        # Timing mode selector
        timing_frame = tk.Frame(parent, bg="#2C3E50")
        timing_frame.pack(pady=10)
        
        timing_label = tk.Label(
            timing_frame,
            text="Timing Mode:",
            font=("Arial", 11, "bold"),
            bg="#2C3E50",
            fg="#ECF0F1"
        )
        timing_label.pack(side=tk.LEFT, padx=5)
        
        self.timing_mode_var = tk.StringVar(value="Normal")
        timing_selector = ttk.Combobox(
            timing_frame,
            textvariable=self.timing_mode_var,
            values=["Normal", "Rush Hour"],
            state="readonly",
            font=("Arial", 11),
            width=15
        )
        timing_selector.pack(side=tk.LEFT, padx=5)
        timing_selector.bind("<<ComboboxSelected>>", self.change_timing_mode)
    
    def create_status_display(self, parent):
        """
        Create status information display area.
        Args:
            parent: Parent frame to contain status display
        """
        status_label = tk.Label(
            parent,
            text="System Status",
            font=("Arial", 14, "bold"),
            bg="#34495E",
            fg="#ECF0F1"
        )
        status_label.pack(pady=5)
        
        # Status text area with scrollbar
        status_container = tk.Frame(parent, bg="#34495E")
        status_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        scrollbar = tk.Scrollbar(status_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.status_text = tk.Text(
            status_container,
            height=8,
            font=("Courier", 10),
            bg="#1C1C1C",
            fg="#00FF00",
            yscrollcommand=scrollbar.set,
            relief=tk.SUNKEN,
            bd=2
        )
        self.status_text.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.status_text.yview)
        
        # Save logs button
        save_button = tk.Button(
            parent,
            text="💾 Save Logs",
            font=("Arial", 10),
            bg="#16A085",
            fg="white",
            command=self.save_logs,
            relief=tk.RAISED,
            bd=2
        )
        save_button.pack(pady=5)
    
    def update_lights(self):
        """Update the visual display of traffic lights based on current FSM state."""
        colors = self.fsm.get_light_colors()
        
        # Color constants
        RED_ON = "#FF0000"
        RED_OFF = "#400000"
        YELLOW_ON = "#FFFF00"
        YELLOW_OFF = "#404000"
        GREEN_ON = "#00FF00"
        GREEN_OFF = "#004000"
        
        # Update North-South lights
        self.ns_red.itemconfig(
            self.ns_red_circle,
            fill=RED_ON if colors['ns_red'] else RED_OFF
        )
        self.ns_yellow.itemconfig(
            self.ns_yellow_circle,
            fill=YELLOW_ON if colors['ns_yellow'] else YELLOW_OFF
        )
        self.ns_green.itemconfig(
            self.ns_green_circle,
            fill=GREEN_ON if colors['ns_green'] else GREEN_OFF
        )
        
        # Update East-West lights
        self.ew_red.itemconfig(
            self.ew_red_circle,
            fill=RED_ON if colors['ew_red'] else RED_OFF
        )
        self.ew_yellow.itemconfig(
            self.ew_yellow_circle,
            fill=YELLOW_ON if colors['ew_yellow'] else YELLOW_OFF
        )
        self.ew_green.itemconfig(
            self.ew_green_circle,
            fill=GREEN_ON if colors['ew_green'] else GREEN_OFF
        )
        
        # Update pedestrian indicator
        if colors['pedestrian']:
            self.pedestrian_indicator.config(text="WALK", bg="#00AA00")
        else:
            self.pedestrian_indicator.config(text="WAIT", bg="#8B0000")
        
        # Handle emergency mode blinking
        if self.fsm.current_state == TrafficState.EMERGENCY_MODE:
            self.start_emergency_blink()
        else:
            self.stop_emergency_blink()
    
    def start_emergency_blink(self):
        """Start blinking yellow lights for emergency mode."""
        if self.blink_timer_id is None:
            self.blink_emergency_lights()
    
    def blink_emergency_lights(self):
        """Toggle yellow lights on/off for emergency mode."""
        if self.fsm.current_state == TrafficState.EMERGENCY_MODE:
            YELLOW_ON = "#FFFF00"
            YELLOW_OFF = "#404000"
            
            color = YELLOW_ON if self.blink_state else YELLOW_OFF
            
            # Blink all yellow lights
            self.ns_yellow.itemconfig(self.ns_yellow_circle, fill=color)
            self.ew_yellow.itemconfig(self.ew_yellow_circle, fill=color)
            
            # Turn off other lights
            self.ns_red.itemconfig(self.ns_red_circle, fill="#400000")
            self.ns_green.itemconfig(self.ns_green_circle, fill="#004000")
            self.ew_red.itemconfig(self.ew_red_circle, fill="#400000")
            self.ew_green.itemconfig(self.ew_green_circle, fill="#004000")
            
            self.blink_state = not self.blink_state
            self.blink_timer_id = self.root.after(500, self.blink_emergency_lights)
    
    def stop_emergency_blink(self):
        """Stop emergency blinking."""
        if self.blink_timer_id is not None:
            self.root.after_cancel(self.blink_timer_id)
            self.blink_timer_id = None
            self.blink_state = False
    
    def update_status_display(self):
        """Update the status text area with current system information."""
        self.status_text.delete(1.0, tk.END)
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        status_info = f"""
╔══════════════════════════════════════════════════════════════╗
║  Traffic Light Control System - Status Report               ║
╚══════════════════════════════════════════════════════════════╝

⏰ Time: {timestamp}
🔄 Current State: {self.fsm.current_state.value}
⚡ Simulation: {"RUNNING" if self.is_running else "STOPPED"}
🕐 Timing Mode: {self.fsm.timing_mode.value}
🚨 Emergency Mode: {"ACTIVE" if self.fsm.emergency_mode_active else "INACTIVE"}
🚶 Pedestrian Request: {"PENDING" if self.fsm.pedestrian_request_pending else "NONE"}
📊 Total Transitions: {self.fsm.transition_count}

Current Light Configuration:
─────────────────────────────
"""
        
        colors = self.fsm.get_light_colors()
        status_info += f"  North-South: "
        if colors['ns_red']:
            status_info += "🔴 RED"
        elif colors['ns_yellow']:
            status_info += "🟡 YELLOW"
        elif colors['ns_green']:
            status_info += "🟢 GREEN"
        
        status_info += f"\n  East-West:   "
        if colors['ew_red']:
            status_info += "🔴 RED"
        elif colors['ew_yellow']:
            status_info += "🟡 YELLOW"
        elif colors['ew_green']:
            status_info += "🟢 GREEN"
        
        if colors['pedestrian']:
            status_info += "\n  Pedestrian:  🚶 WALK"
        
        self.status_text.insert(1.0, status_info)
    
    def start_simulation(self):
        """Start the traffic light simulation cycle."""
        if not self.is_running:
            self.is_running = True
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            self.add_log_message("🟢 Simulation STARTED")
            self.run_cycle()
    
    def stop_simulation(self):
        """Stop the traffic light simulation cycle."""
        if self.is_running:
            self.is_running = False
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            if self.timer_id is not None:
                self.root.after_cancel(self.timer_id)
                self.timer_id = None
            self.add_log_message("🔴 Simulation STOPPED")
    
    def reset_simulation(self):
        """Reset the simulation to initial state."""
        self.stop_simulation()
        self.fsm = TrafficLightFSM()
        self.update_lights()
        self.update_status_display()
        self.add_log_message("↻ Simulation RESET to initial state")
    
    def run_cycle(self):
        """
        Main simulation loop - handles state transitions and timing.
        Uses Tkinter's after() method to avoid blocking the GUI.
        """
        if self.is_running:
            # Update display
            self.update_lights()
            self.update_status_display()
            
            # Get duration for current state
            duration = self.fsm.get_current_duration()
            duration_ms = int(duration * 1000)  # Convert to milliseconds
            
            # Schedule next transition
            self.timer_id = self.root.after(duration_ms, self.transition_and_continue)
    
    def transition_and_continue(self):
        """Execute state transition and continue the cycle."""
        if self.is_running:
            self.fsm.transition_to_next_state()
            self.run_cycle()
    
    def request_pedestrian_crossing(self):
        """Handle pedestrian crossing button press."""
        if self.is_running:
            message = self.fsm.request_pedestrian_crossing()
            self.add_log_message(f"🚶 {message}")
            self.update_status_display()
        else:
            messagebox.showwarning("Warning", "Please start the simulation first!")
    
    def toggle_emergency(self):
        """Toggle emergency mode on/off."""
        is_active = self.fsm.toggle_emergency_mode()
        
        if is_active:
            self.emergency_button.config(
                text="🚨 EMERGENCY MODE: ON",
                bg="#C0392B"
            )
            self.add_log_message("🚨 EMERGENCY MODE ACTIVATED - All lights blinking yellow")
        else:
            self.emergency_button.config(
                text="🚨 EMERGENCY MODE: OFF",
                bg="#E67E22"
            )
            self.add_log_message("✅ Emergency mode deactivated - Resuming normal operation")
        
        self.update_lights()
        self.update_status_display()
    
    def change_timing_mode(self, event):
        """
        Change timing mode between Normal and Rush Hour.
        Args:
            event: Combobox selection event
        """
        selected_mode = self.timing_mode_var.get()
        
        if selected_mode == "Normal":
            self.fsm.set_timing_mode(TimingMode.NORMAL)
            self.add_log_message("⏱️ Timing mode changed to NORMAL")
        elif selected_mode == "Rush Hour":
            self.fsm.set_timing_mode(TimingMode.RUSH_HOUR)
            self.add_log_message("⏱️ Timing mode changed to RUSH HOUR (Extended NS green time)")
        
        self.update_status_display()
    
    def add_log_message(self, message):
        """
        Add a timestamped message to the status display.
        Args:
            message: Message to log
        """
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_line = f"[{timestamp}] {message}\n"
        self.status_text.insert(tk.END, log_line)
        self.status_text.see(tk.END)
    
    def save_logs(self):
        """Save simulation logs to a file."""
        # Create logs directory if it doesn't exist
        logs_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
        os.makedirs(logs_dir, exist_ok=True)
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(logs_dir, f"traffic_log_{timestamp}.json")
        
        if self.fsm.save_logs(filepath):
            messagebox.showinfo("Success", f"Logs saved successfully to:\n{filepath}")
            self.add_log_message(f"💾 Logs saved to {filepath}")
        else:
            messagebox.showerror("Error", "Failed to save logs!")


def main():
    """
    Main entry point for the Traffic Light Simulation System.
    Creates the Tkinter root window and starts the application.
    """
    root = tk.Tk()
    app = TrafficLightGUI(root)
    
    # Center window on screen
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    root.mainloop()


if __name__ == "__main__":
    main()
