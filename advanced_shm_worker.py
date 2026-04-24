# advanced_shm_worker.py
import numpy as np
from multiprocessing import shared_memory, Semaphore
import time
import sys

def main():
    # Create semaphore for synchronization
    semaphore = Semaphore(1)  # Binary semaphore (mutex)
    
    # Create shared memory
    shm = shared_memory.SharedMemory(create=True, size=10 * 8)
    shared_array = np.ndarray((10,), dtype=np.float64, buffer=shm.buf)
    
    print(f"ADV_SHM_NAME:{shm.name}")
    print(f"SEMAPHORE_NAME:{id(semaphore)}")  # Simplified for demo
    sys.stdout.flush()
    
    try:
        value = 0.0
        writer_count = 0
        
        while True:
            # Acquire semaphore before writing
            semaphore.acquire()
            
            # Critical section - writing to shared memory
            for i in range(10):
                shared_array[i] = (value + i) % 100
            writer_count += 1
            
            # Release semaphore
            semaphore.release()
            
            value += 3.0
            if value > 100:
                value = 0.0
            
            # Print writer status
            if writer_count % 10 == 0:
                print(f"Writer: {writer_count} updates completed")
                sys.stdout.flush()
            
            time.sleep(0.3)
            
    except KeyboardInterrupt:
        pass
    finally:
        semaphore = None
        shm.close()
        shm.unlink()

if __name__ == "__main__":
    main()