# message_queue_demo.py
from multiprocessing import Queue, Process
import time
import random

class MessageQueueSystem:
    def __init__(self):
        self.task_queue = Queue()
        self.result_queue = Queue()
    
    def producer(self, producer_id):
        """Produces messages/tasks"""
        for i in range(10):
            task = f"Task_{producer_id}_{i}"
            data = random.randint(1, 100)
            message = {"task": task, "data": data}
            
            self.task_queue.put(message)
            print(f"📤 Producer {producer_id}: Sent {task} with data {data}")
            time.sleep(random.uniform(0.5, 1.5))
        
        # Send termination signal
        self.task_queue.put(None)
        print(f"✅ Producer {producer_id}: Finished")
    
    def consumer(self, consumer_id):
        """Consumes/processes messages"""
        while True:
            message = self.task_queue.get()
            
            if message is None:
                print(f"📥 Consumer {consumer_id}: Received termination signal")
                break
            
            # Process the message
            task = message["task"]
            data = message["data"]
            
            # Simulate processing
            result = data * 2
            time.sleep(random.uniform(0.3, 0.8))
            
            output = {
                "consumer": consumer_id,
                "task": task,
                "input": data,
                "output": result,
                "timestamp": time.strftime("%H:%M:%S")
            }
            
            self.result_queue.put(output)
            print(f"🔄 Consumer {consumer_id}: Processed {task} -> {result}")
    
    def run_demo(self):
        """Run the message queue demo"""
        print("🚀 Starting Message Queue Demo...")
        
        # Create producer and consumer processes
        producers = [Process(target=self.producer, args=(i,)) for i in range(2)]
        consumers = [Process(target=self.consumer, args=(i,)) for i in range(3)]
        
        # Start all processes
        for p in producers + consumers:
            p.start()
        
        # Wait for producers to finish
        for p in producers:
            p.join()
        
        # Wait a bit for consumers to process
        time.sleep(2)
        
        # Terminate consumers
        for p in consumers:
            p.terminate()
        
        print("✅ Message Queue Demo Completed!")

if __name__ == "__main__":
    mq = MessageQueueSystem()
    mq.run_demo()