# pipe_worker.py
import sys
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
        response = f"Pipe Worker received: '{message}' at {time.strftime('%X')}"
        print(response)
        sys.stdout.flush()

if __name__ == "__main__":
    main()