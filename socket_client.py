# socket_client.py
import socket
import json
import sys

class IPCSocketClient:
    def __init__(self, host='localhost', port=9999):
        self.host = host
        self.port = port
        self.client_socket = None
    
    def connect(self):
        """Connect to the server"""
        try:
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.connect((self.host, self.port))
            print(f"✅ Connected to server at {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def send_message(self, message):
        """Send a message to the server"""
        try:
            self.client_socket.send(message.encode('utf-8'))
            
            # Receive response
            response_data = self.client_socket.recv(1024)
            response = json.loads(response_data.decode('utf-8'))
            
            print(f"📥 Server response: {response}")
            return response
        except Exception as e:
            print(f"❌ Error sending message: {e}")
            return None
    
    def close(self):
        """Close the connection"""
        if self.client_socket:
            self.client_socket.close()
            print("🔌 Connection closed")

if __name__ == "__main__":
    client = IPCSocketClient()
    
    if client.connect():
        while True:
            message = input("\n💬 Enter message (or 'quit' to exit): ")
            if message.lower() == 'quit':
                break
            
            client.send_message(message)
        
        client.close()