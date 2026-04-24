# shm_worker.py
import sys
import numpy as np
from multiprocessing import shared_memory
import time
import os

def main():
    try:
        # Create a shared memory block for 10 floats
        shm = shared_memory.SharedMemory(create=True, size=10 * 8)
        shared_array = np.ndarray((10,), dtype=np.float64, buffer=shm.buf)
        
        # Print the name so GUI can find it
        print(f"SHM_NAME:{shm.name}")
        sys.stdout.flush()  # Important for real-time communication
        
        # Initialize with zeros
        shared_array[:] = 0
        
        # Generate increasing values
        value = 0.0
        while True:
            for i in range(10):
                shared_array[i] = (value + i) % 100  # Keep between 0-100
            value += 5.0
            if value > 100:
                value = 0.0
            time.sleep(0.3)  # Update every 0.3 seconds
            
    except Exception as e:
        print(f"Error in shared memory worker: {e}")
        sys.stdout.flush()
    finally:
        # Cleanup (this won't run normally, but good practice)
        if 'shm' in locals():
            shm.close()
            shm.unlink()

if __name__ == "__main__":
    main()