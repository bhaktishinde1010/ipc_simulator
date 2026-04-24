import sys
import numpy as np
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
from multiprocessing import shared_memory, Queue
import threading
import time
import os
import random

class SharedMemoryWorker(QThread):
    data_updated = Signal(np.ndarray)
    status_updated = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.running = False
        self.shm = None
        self.shared_array = None
        
    def run(self):
        try:
            # Create shared memory
            self.shm = shared_memory.SharedMemory(create=True, size=10 * 8)
            self.shared_array = np.ndarray((10,), dtype=np.float64, buffer=self.shm.buf)
            
            self.status_updated.emit(f"Connected to: {self.shm.name[:8]}...")
            
            value = 0.0
            self.running = True
            
            while self.running:
                for i in range(10):
                    self.shared_array[i] = (value + i) % 100
                value += 5.0
                if value > 100:
                    value = 0.0
                
                # Emit data
                data = np.copy(self.shared_array)
                self.data_updated.emit(data)
                
                time.sleep(0.3)
                
        except Exception as e:
            self.status_updated.emit(f"Error: {str(e)[:30]}")
        finally:
            self.cleanup()
    
    def cleanup(self):
        self.running = False
        if self.shm:
            try:
                self.shm.close()
                self.shm.unlink()
            except:
                pass
    
    def stop(self):
        self.running = False
        self.cleanup()

class PipeWorker(QThread):
    message_received = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.running = False
        self.parent_process = None
        self.output_thread = None
        
    def run(self):
        try:
            import subprocess
            
            # Create temporary worker script
            worker_script = '''import sys
import time

def main():
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        message = line.strip()
        if message.lower() == 'exit':
            print("Pipe worker: Exiting.")
            break
        response = f"Pipe Worker received: '{message}' at {time.strftime('%H:%M:%S')}"
        print(response)
        sys.stdout.flush()

if __name__ == "__main__":
    main()
'''
            # Write worker script
            with open("pipe_worker_temp.py", "w") as f:
                f.write(worker_script)
            
            # Start process
            self.parent_process = subprocess.Popen(
                [sys.executable, "pipe_worker_temp.py"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            self.running = True
            
            # Read output in a separate thread
            def read_output():
                while self.running and self.parent_process:
                    try:
                        line = self.parent_process.stdout.readline()
                        if line:
                            self.message_received.emit(line.strip())
                        else:
                            break
                    except:
                        break
            
            self.output_thread = threading.Thread(target=read_output)
            self.output_thread.daemon = True
            self.output_thread.start()
            
        except Exception as e:
            self.message_received.emit(f"Error: {str(e)}")
    
    def send_message(self, message):
        if self.parent_process and self.parent_process.stdin:
            try:
                self.parent_process.stdin.write(f"{message}\n")
                self.parent_process.stdin.flush()
                return True
            except:
                return False
        return False
    
    def stop(self):
        self.running = False
        if self.parent_process:
            try:
                self.parent_process.terminate()
                self.parent_process.wait(timeout=2)
            except:
                try:
                    self.parent_process.kill()
                except:
                    pass

class QueueDemo(QThread):
    message_emitted = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.running = False
        
    def run(self):
        self.running = True
        self.message_emitted.emit("🚀 Starting Producer-Consumer Demo...")
        
        task_queue = Queue()
        
        def producer(pid):
            for i in range(5):
                if not self.running:
                    break
                task = f"Task_{pid}_{i}"
                data = random.randint(1, 50)
                task_queue.put((task, data))
                self.message_emitted.emit(f"📤 Producer {pid}: Sent {task} (data={data})")
                time.sleep(0.5)
            task_queue.put(None)
        
        def consumer(cid):
            while self.running:
                try:
                    item = task_queue.get(timeout=1)
                    if item is None:
                        break
                    task, data = item
                    result = data * 2
                    self.message_emitted.emit(f"📥 Consumer {cid}: Processed {task} -> {result}")
                    time.sleep(0.3)
                except:
                    break
        
        # Create and start threads
        producers = []
        consumers = []
        
        for i in range(2):
            p = threading.Thread(target=producer, args=(i,))
            p.daemon = True
            p.start()
            producers.append(p)
        
        for i in range(3):
            c = threading.Thread(target=consumer, args=(i,))
            c.daemon = True
            c.start()
            consumers.append(c)
        
        # Wait for producers
        for p in producers:
            p.join(timeout=3)
        
        time.sleep(1)
        self.message_emitted.emit("✅ Demo Completed!")
        self.running = False

class AdvancedIPCSimulator(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Advanced IPC Simulator - Complete Suite")
        self.setMinimumSize(1200, 800)
        
        # Initialize variables
        self.pipe_worker = None
        self.shm_worker = None
        self.queue_demo = None
        
        self.setup_ui()
        
    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Title
        title = QLabel("🚀 Advanced Inter-Process Communication (IPC) Simulator")
        title.setStyleSheet("""
            font-size: 24px; 
            font-weight: bold; 
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #667eea, stop:1 #764ba2);
            color: white;
            padding: 15px;
            border-radius: 10px;
        """)
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)
        
        # Tab widget
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 2px solid #555; background: #1e1e1e; border-radius: 8px; }
            QTabBar::tab { background: #3c3c3c; color: white; padding: 10px 20px; margin: 2px; border-radius: 5px; font-size: 13px; }
            QTabBar::tab:selected { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #667eea, stop:1 #764ba2); }
        """)
        
        # Add tabs
        self.tabs.addTab(self.create_pipe_tab(), "📨 Pipes")
        self.tabs.addTab(self.create_shm_tab(), "💾 Shared Memory")
        self.tabs.addTab(self.create_queue_tab(), "📬 Message Queue")
        self.tabs.addTab(self.create_signal_tab(), "⚡ Signals")
        
        main_layout.addWidget(self.tabs)
        
        # Status bar
        self.statusBar().showMessage("Ready | IPC Simulator v3.0")
        self.statusBar().setStyleSheet("background: #2d2d2d; color: white;")
        
        # Global style
        self.setStyleSheet("""
            QMainWindow { background: #1e1e1e; }
            QLabel { color: white; }
            QTextEdit, QPlainTextEdit { 
                background: #2d2d2d; 
                color: #dcdcdc; 
                border: 1px solid #555; 
                border-radius: 5px;
                font-family: 'Consolas', monospace;
                font-size: 12px;
            }
            QPushButton { 
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #667eea, stop:1 #764ba2);
                color: white; 
                border: none; 
                padding: 8px 15px; 
                border-radius: 5px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #764ba2, stop:1 #667eea); }
            QPushButton:disabled { background: #555; }
            QGroupBox { color: #667eea; border: 2px solid #555; border-radius: 8px; margin-top: 10px; font-weight: bold; font-size: 13px; }
            QProgressBar { background: #2d2d2d; border: 1px solid #555; border-radius: 5px; text-align: center; color: white; }
            QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #667eea, stop:1 #764ba2); border-radius: 4px; }
        """)
    
    def create_pipe_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Output area
        output_group = QGroupBox("📡 Communication Log")
        output_layout = QVBoxLayout(output_group)
        self.pipe_output = QTextEdit()
        self.pipe_output.setReadOnly(True)
        output_layout.addWidget(self.pipe_output)
        layout.addWidget(output_group)
        
        # Input area
        input_group = QGroupBox("✏️ Send Message")
        input_layout = QVBoxLayout(input_group)
        
        self.pipe_input = QLineEdit()
        self.pipe_input.setPlaceholderText("Type your message here and press Enter...")
        self.pipe_input.returnPressed.connect(self.send_pipe_message)
        
        btn_layout = QHBoxLayout()
        send_btn = QPushButton("🚀 Send Message")
        clear_btn = QPushButton("🗑️ Clear Log")
        start_btn = QPushButton("▶️ Start Pipe Worker")
        
        btn_layout.addWidget(send_btn)
        btn_layout.addWidget(clear_btn)
        btn_layout.addWidget(start_btn)
        
        input_layout.addWidget(self.pipe_input)
        input_layout.addLayout(btn_layout)
        layout.addWidget(input_group)
        
        # Connect buttons
        send_btn.clicked.connect(self.send_pipe_message)
        clear_btn.clicked.connect(lambda: self.pipe_output.clear())
        start_btn.clicked.connect(self.start_pipe_worker)
        
        # Start worker automatically
        self.start_pipe_worker()
        
        return tab
    
    def start_pipe_worker(self):
        """Start the pipe worker"""
        if self.pipe_worker:
            self.pipe_worker.stop()
            self.pipe_worker = None
        
        self.pipe_worker = PipeWorker()
        self.pipe_worker.message_received.connect(self.handle_pipe_message)
        self.pipe_worker.start()
        self.pipe_output.append("✅ Pipe worker started successfully!")
    
    def handle_pipe_message(self, message):
        """Handle received pipe message"""
        self.pipe_output.append(f"📥 {message}")
    
    def send_pipe_message(self):
        """Send message through pipe"""
        message = self.pipe_input.text().strip()
        if not message:
            return
        
        if self.pipe_worker and self.pipe_worker.send_message(message):
            self.pipe_output.append(f"📤 Sent: {message}")
            self.pipe_input.clear()
            self.statusBar().showMessage(f"Message sent: {message}", 2000)
        else:
            self.pipe_output.append("❌ Failed to send message. Restarting worker...")
            self.start_pipe_worker()
    
    def create_shm_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Data visualization with progress bars
        viz_group = QGroupBox("📊 Shared Memory Data (10 Channels)")
        viz_layout = QGridLayout(viz_group)
        
        self.progress_bars = []
        self.value_labels = []
        
        for i in range(10):
            row = i // 5
            col = i % 5
            
            container = QWidget()
            container_layout = QVBoxLayout(container)
            container_layout.setSpacing(5)
            
            label = QLabel(f"Channel {i}")
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("font-weight: bold; color: #667eea; font-size: 11px;")
            
            progress = QProgressBar()
            progress.setRange(0, 100)
            progress.setFormat("%v")
            progress.setFixedHeight(25)
            
            value_label = QLabel("0.0")
            value_label.setAlignment(Qt.AlignCenter)
            value_label.setStyleSheet("font-family: monospace; font-size: 12px; color: #4CAF50;")
            
            container_layout.addWidget(label)
            container_layout.addWidget(progress)
            container_layout.addWidget(value_label)
            
            viz_layout.addWidget(container, row, col)
            
            self.progress_bars.append(progress)
            self.value_labels.append(value_label)
        
        layout.addWidget(viz_group)
        
        # Statistics
        stats_group = QGroupBox("📈 Live Statistics")
        stats_layout = QVBoxLayout(stats_group)
        self.shm_stats_label = QLabel("Click 'Connect' to start receiving data")
        self.shm_stats_label.setStyleSheet("font-family: monospace; font-size: 12px; padding: 5px;")
        stats_layout.addWidget(self.shm_stats_label)
        layout.addWidget(stats_group)
        
        # Controls
        control_group = QGroupBox("🎮 Controls")
        control_layout = QHBoxLayout(control_group)
        
        self.shm_status = QLabel("⚫ Not Connected")
        self.shm_status.setStyleSheet("font-weight: bold;")
        
        connect_btn = QPushButton("🔌 Connect")
        disconnect_btn = QPushButton("🔌 Disconnect")
        
        control_layout.addWidget(self.shm_status)
        control_layout.addStretch()
        control_layout.addWidget(connect_btn)
        control_layout.addWidget(disconnect_btn)
        layout.addWidget(control_group)
        
        # Connect buttons
        connect_btn.clicked.connect(self.connect_shared_memory)
        disconnect_btn.clicked.connect(self.disconnect_shared_memory)
        
        return tab
    
    def connect_shared_memory(self):
        """Connect to shared memory"""
        if self.shm_worker:
            self.disconnect_shared_memory()
        
        self.shm_worker = SharedMemoryWorker()
        self.shm_worker.data_updated.connect(self.update_shm_display)
        self.shm_worker.status_updated.connect(self.update_shm_status)
        self.shm_worker.start()
        
        self.shm_status.setText("🟡 Connecting...")
        self.shm_status.setStyleSheet("color: #FFC107; font-weight: bold;")
    
    def update_shm_status(self, status):
        """Update shared memory status"""
        self.shm_status.setText(f"🟢 {status}")
        self.shm_status.setStyleSheet("color: #4CAF50; font-weight: bold;")
    
    def update_shm_display(self, data):
        """Update the display with shared memory data"""
        for i, value in enumerate(data):
            self.progress_bars[i].setValue(int(value))
            self.value_labels[i].setText(f"{value:.1f}")
        
        # Update statistics
        avg_val = np.mean(data)
        max_val = np.max(data)
        min_val = np.min(data)
        self.shm_stats_label.setText(f"📊 Average: {avg_val:.1f} | Maximum: {max_val:.1f} | Minimum: {min_val:.1f} | Active: {int(np.sum(data > 0))} channels")
    
    def disconnect_shared_memory(self):
        """Disconnect from shared memory"""
        if self.shm_worker:
            self.shm_worker.stop()
            self.shm_worker = None
        
        self.shm_status.setText("⚫ Disconnected")
        self.shm_status.setStyleSheet("color: white; font-weight: bold;")
        
        # Reset displays
        for bar in self.progress_bars:
            bar.setValue(0)
        for label in self.value_labels:
            label.setText("0.0")
        self.shm_stats_label.setText("Disconnected. Click 'Connect' to start.")
    
    def create_queue_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Queue visualization
        queue_group = QGroupBox("📬 Message Queue Demo - Producer Consumer Pattern")
        queue_layout = QVBoxLayout(queue_group)
        
        self.queue_output = QTextEdit()
        self.queue_output.setReadOnly(True)
        self.queue_output.setMinimumHeight(400)
        queue_layout.addWidget(self.queue_output)
        layout.addWidget(queue_group)
        
        # Controls
        control_group = QGroupBox("🎮 Controls")
        control_layout = QHBoxLayout(control_group)
        
        start_queue_btn = QPushButton("▶️ Start Producer-Consumer Demo")
        clear_queue_btn = QPushButton("🗑️ Clear Output")
        
        control_layout.addWidget(start_queue_btn)
        control_layout.addWidget(clear_queue_btn)
        layout.addWidget(control_group)
        
        # Connect buttons
        start_queue_btn.clicked.connect(self.run_queue_demo)
        clear_queue_btn.clicked.connect(self.clear_queue_output)
        
        return tab
    
    def clear_queue_output(self):
        """Clear queue output"""
        self.queue_output.clear()
    
    def run_queue_demo(self):
        """Run message queue demo"""
        if self.queue_demo and self.queue_demo.isRunning():
            self.queue_output.append("⚠️ Demo already running!")
            return
        
        self.queue_output.clear()
        self.queue_demo = QueueDemo()
        self.queue_demo.message_emitted.connect(self.update_queue_output)
        self.queue_demo.start()
    
    def update_queue_output(self, message):
        """Update queue output"""
        self.queue_output.append(message)
        # Auto-scroll to bottom
        scrollbar = self.queue_output.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def create_signal_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Information
        info_group = QGroupBox("ℹ️ Signal Information")
        info_layout = QVBoxLayout(info_group)
        info_text = QLabel("""
        <b>📡 What are Signals in IPC?</b><br>
        Signals are software interrupts used for inter-process communication. They notify processes about events.<br><br>
        
        <b>🔔 Common Signals:</b><br>
        • <b>SIGINT (2)</b> - Interrupt from keyboard (Ctrl+C) - Graceful shutdown<br>
        • <b>SIGTERM (15)</b> - Termination signal - Request process termination<br>
        • <b>SIGKILL (9)</b> - Force kill - Cannot be caught or ignored<br>
        • <b>SIGUSR1 (10)</b> - User-defined signal 1 - Custom communication<br>
        • <b>SIGUSR2 (12)</b> - User-defined signal 2 - Custom communication<br><br>
        
        <b>💡 Use Cases:</b><br>
        • Graceful shutdown of servers and daemons<br>
        • Reloading configuration files without restart<br>
        • Notifying parent processes about child events<br>
        • Coordinating between related processes
        """)
        info_text.setWordWrap(True)
        info_text.setStyleSheet("font-size: 12px; line-height: 1.5;")
        info_layout.addWidget(info_text)
        layout.addWidget(info_group)
        
        # Demo controls
        demo_group = QGroupBox("🎮 Interactive Signal Demo")
        demo_layout = QVBoxLayout(demo_group)
        
        demo_info = QLabel("""
        <b>How this demo works:</b><br>
        This demonstrates how signals can be used for process communication.<br>
        Click the button below to see a simulation of signal handling.
        """)
        demo_info.setWordWrap(True)
        demo_layout.addWidget(demo_info)
        
        self.signal_output = QTextEdit()
        self.signal_output.setReadOnly(True)
        self.signal_output.setMaximumHeight(250)
        
        btn_layout = QHBoxLayout()
        start_signal_btn = QPushButton("▶️ Run Signal Handler Demo")
        clear_signal_btn = QPushButton("🗑️ Clear Output")
        
        btn_layout.addWidget(start_signal_btn)
        btn_layout.addWidget(clear_signal_btn)
        
        demo_layout.addWidget(self.signal_output)
        demo_layout.addLayout(btn_layout)
        layout.addWidget(demo_group)
        
        # Connect buttons
        start_signal_btn.clicked.connect(self.run_signal_demo)
        clear_signal_btn.clicked.connect(lambda: self.signal_output.clear())
        
        return tab
    
    def run_signal_demo(self):
        """Run signal handling demo without thread crashes"""
        self.signal_output.clear()
        self.signal_output.append("🟢 Signal Handler Demo Started")
        self.signal_output.append("=" * 50)
        
        # Run in a separate thread to not block UI
        def demo():
            try:
                self.signal_output.append("📢 Signal handlers registered")
                self.signal_output.append("💡 Simulating different signal types...")
                self.signal_output.append("")
                
                # Simulate different signals
                signals_info = [
                    (2, "SIGINT (Interrupt)", "Used for graceful shutdown (Ctrl+C)"),
                    (10, "SIGUSR1 (User Signal 1)", "Custom user-defined signal"),
                    (15, "SIGTERM (Termination)", "Request process termination"),
                    (12, "SIGUSR2 (User Signal 2)", "Another custom user signal")
                ]
                
                for signum, name, description in signals_info:
                    time.sleep(1)
                    self.signal_output.append(f"⚡ Received {name} signal (Number: {signum})")
                    self.signal_output.append(f"   📝 {description}")
                    self.signal_output.append("")
                
                self.signal_output.append("✅ Demo completed successfully!")
                self.signal_output.append("💡 In real applications, signals are sent using os.kill(pid, signal.SIGTERM)")
                
            except Exception as e:
                self.signal_output.append(f"❌ Error in demo: {str(e)}")
        
        # Run demo in thread
        threading.Thread(target=demo, daemon=True).start()
    
    def closeEvent(self, event):
        """Clean up on close"""
        if self.pipe_worker:
            self.pipe_worker.stop()
        if self.shm_worker:
            self.shm_worker.stop()
        if self.queue_demo and self.queue_demo.isRunning():
            self.queue_demo.running = False
            self.queue_demo.wait(2000)
        
        # Clean up temporary files
        try:
            if os.path.exists("pipe_worker_temp.py"):
                os.remove("pipe_worker_temp.py")
        except:
            pass
        
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AdvancedIPCSimulator()
    window.show()
    sys.exit(app.exec())