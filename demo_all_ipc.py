# demo_all_ipc.py
import subprocess
import time
import sys

def run_demo():
    print("=" * 60)
    print("🚀 IPC Simulator - Complete Demo Suite")
    print("=" * 60)
    
    demos = [
        ("1. Pipes Demo", "python pipe_worker.py"),
        ("2. Shared Memory + Semaphores", "python advanced_shm_worker.py"),
        ("3. Message Queue Demo", "python message_queue_demo.py"),
        ("4. Signal Handling", "python signal_handler.py"),
        ("5. Socket Server", "python socket_server.py"),
        ("6. GUI Application", "python advanced_main.py")
    ]
    
    print("\nAvailable Demos:")
    for i, (name, _) in enumerate(demos, 1):
        print(f"  {i}. {name}")
    
    print("\n💡 Tip: Run 'python advanced_main.py' for the complete GUI experience")
    print("=" * 60)

if __name__ == "__main__":
    run_demo()