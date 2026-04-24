import sys
import numpy as np
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                               QHBoxLayout, QTabWidget, QTextEdit, QPushButton,
                               QLineEdit, QLabel, QProgressBar, QGroupBox,
                               QGridLayout, QMessageBox)
from PySide6.QtCore import QProcess, QTimer, Signal, Qt
import time
import threading

class IPCSimulatorGUI(QMainWindow):
    update_data_signal = Signal(np.ndarray)
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("IPC Simulator: Inter-Process Communication")
        self.setMinimumSize(1000, 750)
        
        # Initialize variables
        self.pipe_process = None
        self.shm_process = None
        self.running = False
        self.update_thread = None
        self.shm = None
        self.shared_array = None
        self.connection_attempts = 0
        
        self.setup_ui()
        
        # Connect the update signal
        self.update_data_signal.connect(self.update_data_display)

    def setup_ui(self):
        # Central Widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(15, 15, 15, 15)

        # Title
        title = QLabel("🔄 Inter-Process Communication (IPC) Simulator")
        title.setStyleSheet("""
            font-size: 24px; 
            font-weight: bold; 
            color: #4CAF50; 
            padding: 10px;
            background-color: #2d2d2d;
            border-radius: 10px;
        """)
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)

        # Tab Widget
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { 
                border: 2px solid #555; 
                background-color: #1e1e1e; 
                border-radius: 8px; 
            }
            QTabBar::tab { 
                background-color: #3c3c3c; 
                color: #ffffff; 
                padding: 12px 25px; 
                margin: 2px; 
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
            }
            QTabBar::tab:selected { 
                background-color: #4CAF50; 
                color: white; 
            }
            QTabBar::tab:hover { 
                background-color: #5c5c5c; 
            }
        """)
        main_layout.addWidget(self.tabs)

        # Create tabs
        self.pipe_tab = QWidget()
        self.shm_tab = QWidget()
        self.tabs.addTab(self.pipe_tab, "📨 Message Passing (Pipes)")
        self.tabs.addTab(self.shm_tab, "💾 Data Sharing (Shared Memory)")

        self.setup_pipe_tab()
        self.setup_shm_tab()

        # Apply global dark theme
        self.setStyleSheet("""
            QMainWindow { background-color: #1e1e1e; }
            QLabel { color: #ffffff; }
            QTextEdit { 
                background-color: #2d2d2d; 
                color: #dcdcdc; 
                border: 2px solid #555; 
                border-radius: 8px; 
                padding: 10px;
                font-family: 'Consolas', monospace;
                font-size: 12px;
            }
            QPushButton { 
                background-color: #4CAF50; 
                color: white; 
                border: none; 
                padding: 10px 20px; 
                border-radius: 8px;
                font-weight: bold;
                font-size: 13px;
                min-width: 150px;
            }
            QPushButton:hover { background-color: #45a049; }
            QPushButton:pressed { background-color: #3d8b40; }
            QPushButton:disabled { background-color: #555; }
            QLineEdit { 
                background-color: #2d2d2d; 
                color: #dcdcdc; 
                border: 2px solid #555; 
                border-radius: 8px; 
                padding: 10px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 2px solid #4CAF50;
            }
            QProgressBar {
                background-color: #2d2d2d;
                border: 2px solid #555;
                border-radius: 6px;
                text-align: center;
                color: white;
                font-weight: bold;
                height: 25px;
            }
            QProgressBar::chunk {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4CAF50, stop:1 #8BC34A);
                border-radius: 4px;
            }
            QGroupBox {
                color: #4CAF50;
                border: 2px solid #555;
                border-radius: 10px;
                margin-top: 15px;
                font-weight: bold;
                font-size: 14px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
            }
        """)

    def setup_pipe_tab(self):
        layout = QVBoxLayout(self.pipe_tab)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)

        # Communication Log
        log_group = QGroupBox("📡 Communication Log")
        log_layout = QVBoxLayout(log_group)
        self.pipe_output = QTextEdit()
        self.pipe_output.setReadOnly(True)
        self.pipe_output.setMinimumHeight(450)
        log_layout.addWidget(self.pipe_output)
        layout.addWidget(log_group)

        # Message Input
        input_group = QGroupBox("✏️ Send Message")
        input_layout = QHBoxLayout(input_group)
        self.pipe_input = QLineEdit()
        self.pipe_input.setPlaceholderText("Type your message here and press Enter...")
        self.pipe_input.returnPressed.connect(self.send_via_pipe)
        self.pipe_send_btn = QPushButton("🚀 Send Message")
        input_layout.addWidget(self.pipe_input)
        input_layout.addWidget(self.pipe_send_btn)
        layout.addWidget(input_group)
        
        # Clear button
        clear_btn = QPushButton("🗑️ Clear Log")
        clear_btn.clicked.connect(lambda: self.pipe_output.clear())
        clear_btn.setStyleSheet("background-color: #f44336;")
        layout.addWidget(clear_btn)

        self.pipe_send_btn.clicked.connect(self.send_via_pipe)
        
        # Start pipe worker
        self.start_pipe_worker()

    def start_pipe_worker(self):
        try:
            self.pipe_process = QProcess()
            self.pipe_process.setProcessChannelMode(QProcess.MergedChannels)
            self.pipe_process.readyReadStandardOutput.connect(self.handle_pipe_output)
            self.pipe_process.start(sys.executable, ["pipe_worker.py"])
            
            if self.pipe_process.waitForStarted(5000):
                self.pipe_output.append("✅ Pipe worker started successfully!")
                self.pipe_output.append("💡 Tip: Type messages below and press Enter to send them through the pipe.\n")
            else:
                self.pipe_output.append("❌ Error: Could not start pipe worker process.")
        except Exception as e:
            self.pipe_output.append(f"❌ Error: {str(e)}")

    def handle_pipe_output(self):
        data = self.pipe_process.readAllStandardOutput()
        message = data.data().decode().strip()
        if message:
            self.pipe_output.append(f"📥 {message}")

    def send_via_pipe(self):
        message = self.pipe_input.text().strip()
        if not message:
            return
            
        if self.pipe_process is None or self.pipe_process.state() != QProcess.Running:
            self.pipe_output.append("⚠️ Pipe worker is not running. Restarting...")
            self.start_pipe_worker()
            return
            
        self.pipe_process.write(f"{message}\n".encode())
        self.pipe_output.append(f"📤 [GUI SENT] {message}")
        self.pipe_input.clear()

    def setup_shm_tab(self):
        layout = QVBoxLayout(self.shm_tab)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)

        # Data Visualization
        viz_group = QGroupBox("📊 Real-time Shared Memory Data (10 Channels)")
        viz_layout = QGridLayout(viz_group)
        
        self.progress_bars = []
        self.value_labels = []
        
        # Create 10 progress bars in a grid (2x5)
        for i in range(10):
            row = i // 5
            col = i % 5
            
            container = QWidget()
            container_layout = QVBoxLayout(container)
            container_layout.setSpacing(5)
            
            label = QLabel(f"Channel {i}")
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("font-weight: bold; color: #4CAF50; font-size: 12px;")
            
            progress = QProgressBar()
            progress.setRange(0, 100)
            progress.setFormat("%v")
            progress.setFixedHeight(30)
            
            value_label = QLabel("0.0")
            value_label.setAlignment(Qt.AlignCenter)
            value_label.setStyleSheet("font-family: monospace; font-weight: bold; font-size: 14px;")
            
            container_layout.addWidget(label)
            container_layout.addWidget(progress)
            container_layout.addWidget(value_label)
            
            viz_layout.addWidget(container, row, col)
            
            self.progress_bars.append(progress)
            self.value_labels.append(value_label)
        
        layout.addWidget(viz_group)
        
        # Statistics Display
        stats_group = QGroupBox("📈 Live Statistics")
        stats_layout = QVBoxLayout(stats_group)
        self.stats_label = QLabel("💡 Click 'Connect' to start receiving shared memory data")
        self.stats_label.setStyleSheet("font-family: monospace; font-size: 13px; padding: 10px;")
        self.stats_label.setAlignment(Qt.AlignCenter)
        stats_layout.addWidget(self.stats_label)
        layout.addWidget(stats_group)
        
        # Control Panel
        control_group = QGroupBox("🎮 Controls")
        control_layout = QHBoxLayout(control_group)
        
        self.shm_status_label = QLabel("⚫ Status: Not Connected")
        self.shm_status_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        
        self.shm_connect_btn = QPushButton("🔌 Connect to Shared Memory")
        self.shm_disconnect_btn = QPushButton("🔌 Disconnect")
        self.shm_disconnect_btn.setEnabled(False)
        self.shm_disconnect_btn.setStyleSheet("background-color: #f44336;")
        
        control_layout.addWidget(self.shm_status_label)
        control_layout.addStretch()
        control_layout.addWidget(self.shm_connect_btn)
        control_layout.addWidget(self.shm_disconnect_btn)
        layout.addWidget(control_group)

        # Connect buttons
        self.shm_connect_btn.clicked.connect(self.connect_to_shared_memory)
        self.shm_disconnect_btn.clicked.connect(self.disconnect_shared_memory)

    def connect_to_shared_memory(self):
        if self.shm_process is not None:
            return

        self.shm_status_label.setText("🟡 Status: Starting worker...")
        self.shm_status_label.setStyleSheet("color: #FFC107; font-weight: bold;")
        self.shm_connect_btn.setEnabled(False)
        self.connection_attempts = 0
        
        # Start the shared memory worker
        self.shm_process = QProcess()
        self.shm_process.readyReadStandardOutput.connect(self.handle_shm_output)
        self.shm_process.readyReadStandardError.connect(self.handle_shm_error)
        self.shm_process.start(sys.executable, ["shm_worker.py"])
        
        # Timer to check for connection
        self.shm_timer = QTimer()
        self.shm_timer.timeout.connect(self.check_shm_connection)
        self.shm_timer.start(500)
        
        # Timeout after 10 seconds
        QTimer.singleShot(10000, self.connection_timeout)

    def handle_shm_output(self):
        if self.shm_process is None:
            return
            
        data = self.shm_process.readAllStandardOutput()
        output = data.data().decode().strip()
        
        if output and output.startswith("SHM_NAME:"):
            shm_name = output.split(":")[1]
            print(f"Received SHM_NAME: {shm_name}")  # Debug
            
            try:
                # Attach to shared memory
                from multiprocessing import shared_memory
                self.shm = shared_memory.SharedMemory(name=shm_name)
                self.shared_array = np.ndarray((10,), dtype=np.float64, buffer=self.shm.buf)
                
                self.shm_status_label.setText(f"🟢 Status: Connected to '{shm_name}'")
                self.shm_status_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
                self.shm_connect_btn.setEnabled(False)
                self.shm_disconnect_btn.setEnabled(True)
                
                # Stop the timer
                if hasattr(self, 'shm_timer'):
                    self.shm_timer.stop()
                
                # Start data reading thread
                self.running = True
                self.update_thread = threading.Thread(target=self.update_data_loop)
                self.update_thread.daemon = True
                self.update_thread.start()
                
                self.stats_label.setText("✅ Connected! Receiving real-time data...")
                
            except Exception as e:
                self.shm_status_label.setText(f"🔴 Status: Error - {str(e)[:40]}")
                self.shm_connect_btn.setEnabled(True)
                print(f"Error attaching to shared memory: {e}")

    def handle_shm_error(self):
        if self.shm_process is None:
            return
        error = self.shm_process.readAllStandardError()
        error_msg = error.data().decode().strip()
        if error_msg:
            print(f"Worker error: {error_msg}")

    def check_shm_connection(self):
        self.connection_attempts += 1
        if self.connection_attempts > 20:  # 10 seconds
            if hasattr(self, 'shm_timer'):
                self.shm_timer.stop()
            if self.shm_process and self.shm_process.state() == QProcess.Running:
                self.shm_status_label.setText("🟡 Status: Waiting for shared memory name...")
            else:
                self.shm_status_label.setText("🔴 Status: Worker failed to start")
                self.shm_connect_btn.setEnabled(True)

    def connection_timeout(self):
        if self.shm is None and self.shm_process is not None:
            self.shm_status_label.setText("🔴 Status: Connection timeout")
            self.shm_status_label.setStyleSheet("color: #f44336; font-weight: bold;")
            self.shm_connect_btn.setEnabled(True)
            if hasattr(self, 'shm_timer'):
                self.shm_timer.stop()

    def disconnect_shared_memory(self):
        self.running = False
        
        if self.update_thread and self.update_thread.is_alive():
            self.update_thread.join(timeout=2)
        
        if self.shm:
            try:
                self.shm.close()
            except:
                pass
            self.shm = None
        
        if self.shm_process:
            self.shm_process.terminate()
            self.shm_process.waitForFinished(2000)
            self.shm_process = None
        
        self.shared_array = None
        self.shm_status_label.setText("⚫ Status: Disconnected")
        self.shm_status_label.setStyleSheet("color: #ffffff; font-weight: bold;")
        self.shm_connect_btn.setEnabled(True)
        self.shm_disconnect_btn.setEnabled(False)
        
        # Reset displays
        for bar in self.progress_bars:
            bar.setValue(0)
        for label in self.value_labels:
            label.setText("0.0")
        self.stats_label.setText("💡 Disconnected. Click 'Connect' to start receiving data.")

    def update_data_loop(self):
        while self.running and self.shared_array is not None:
            try:
                data = np.copy(self.shared_array)
                self.update_data_signal.emit(data)
                time.sleep(0.2)
            except Exception as e:
                print(f"Error reading shared memory: {e}")
                break

    def update_data_display(self, data):
        # Update progress bars and value labels
        for i, value in enumerate(data):
            self.progress_bars[i].setValue(int(value))
            self.value_labels[i].setText(f"{value:.1f}")
        
        # Update statistics
        avg_value = np.mean(data)
        max_value = np.max(data)
        min_value = np.min(data)
        
        stats_text = f"📊 Statistics | Average: {avg_value:.1f} | Maximum: {max_value:.1f} | Minimum: {min_value:.1f} | Active Channels: {np.sum(data > 0)}"
        self.stats_label.setText(stats_text)

    def closeEvent(self, event):
        """Clean up when closing"""
        self.running = False
        
        if hasattr(self, 'pipe_process') and self.pipe_process is not None:
            self.pipe_process.terminate()
            self.pipe_process.waitForFinished(2000)
            
        if hasattr(self, 'shm_process') and self.shm_process is not None:
            self.shm_process.terminate()
            self.shm_process.waitForFinished(2000)
            
        if hasattr(self, 'shm') and self.shm is not None:
            try:
                self.shm.close()
            except:
                pass
                
        event.accept()

if __name__ == "__main__":
    from multiprocessing import freeze_support
    freeze_support()
    app = QApplication(sys.argv)
    window = IPCSimulatorGUI()
    window.show()
    sys.exit(app.exec())