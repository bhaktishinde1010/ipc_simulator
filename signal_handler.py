# signal_handler.py
import signal
import sys
import time

class SignalProcessor:
    def __init__(self):
        self.running = True
        self.signal_count = 0
        
        # Register signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        # Windows doesn't have SIGUSR1, use SIGBREAK instead
        if sys.platform == "win32":
            signal.signal(signal.SIGBREAK, self.custom_signal_handler)
        else:
            signal.signal(signal.SIGUSR1, self.custom_signal_handler)
    
    def signal_handler(self, signum, frame):
        print(f"\n⚠️ Received signal {signum}")
        if signum in [signal.SIGINT, signal.SIGTERM]:
            print("🛑 Shutting down gracefully...")
            self.running = False
            sys.exit(0)
    
    def custom_signal_handler(self, signum, frame):
        self.signal_count += 1
        print(f"📢 Received custom signal {signum} (Count: {self.signal_count})")
        sys.stdout.flush()
    
    def run(self):
        print("🟢 Signal processor started")
        print("💡 Send signals to see the response:")
        print("   - Ctrl+C: SIGINT (interrupt)")
        print("   - Ctrl+Break: SIGBREAK (custom signal)")
        
        while self.running:
            print(f"📊 Working... Signal count: {self.signal_count}")
            sys.stdout.flush()
            time.sleep(2)

if __name__ == "__main__":
    processor = SignalProcessor()
    processor.run()