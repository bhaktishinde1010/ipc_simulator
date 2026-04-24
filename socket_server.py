# socket_server.py
import socket
import threading
import json
import time

class IPCSocketServer:
    def __init__(self, host='localhost', port=9999):
        self.host = host
        self.port = port
        self.server_socket = None
        self.clients = []
        self.running = True
    
    def start(self):
        """Start the socket server"""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        
        print(f"🌐 Socket Server started on {self.host}:{self.port}")
        print("💡 Waiting for client connections...")
        
        # Accept clients in a separate thread
        accept_thread = threading.Thread(target=self.accept_clients)
        accept_thread.daemon = True
        accept_thread.start()
        
        return self.server_socket
    
    def accept_clients(self):
        """Accept incoming client connections"""
        while self.running:
            try:
                client_socket, address = self.server_socket.accept()
                print(f"🔗 Client connected from {address}")
                
                client_thread = threading.Thread(
                    target=self.handle_client,
                    args=(client_socket, address)
                )
                client_thread.daemon = True
                client_thread.start()
                
                self.clients.append((client_socket, address))
                
            except Exception as e:
                if self.running:
                    print(f"Error accepting client: {e}")
                break
    
    def handle_client(self, client_socket, address):
        """Handle individual client communication"""
        try:
            while self.running:
                data = client_socket.recv(1024)
                if not data:
                    break
                
                message = data.decode('utf-8')
                print(f"📨 Received from {address}: {message}")
                
                # Process and send response
                response = {
                    "status": "received",
                    "message": message,
                    "timestamp": time.strftime("%H:%M:%S"),
                    "server_response": f"Echo: {message}"
                }
                
                client_socket.send(json.dumps(response).encode('utf-8'))
                
        except Exception as e:
            print(f"Error handling client {address}: {e}")
        finally:
            client_socket.close()
            self.clients = [(c, a) for c, a in self.clients if c != client_socket]
            print(f"🔌 Client {address} disconnected")
    
    def stop(self):
        """Stop the server"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()
        print("🛑 Socket Server stopped")

if __name__ == "__main__":
    server = IPCSocketServer()
    server.start()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        server.stop()