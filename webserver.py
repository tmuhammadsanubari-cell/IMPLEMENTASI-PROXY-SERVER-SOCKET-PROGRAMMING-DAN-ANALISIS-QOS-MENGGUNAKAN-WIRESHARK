#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web Server untuk Jaringan Komputer - Tugas Besar
TCP Server (HTTP) port 8000 dan UDP Echo Server port 9000
"""

from socket import *
import threading
import time
import os
from datetime import datetime

# Konfigurasi
TCP_PORT = 8000
UDP_PORT = 9000
WEB_ROOT = os.path.join(os.path.dirname(__file__), 'web')

# Buat direktori web jika belum ada
if not os.path.exists(WEB_ROOT):
    os.makedirs(WEB_ROOT)
    # Buat file index.html default
    with open(os.path.join(WEB_ROOT, 'index.html'), 'w', encoding='utf-8') as f:
        f.write("""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>Web Server Jarkom - Tugas Besar</title></head>
<body><h1>Web Server Jarkom - Tugas Besar</h1>
<p>Server berjalan dengan baik!</p>
<p>TCP Port: 8000 (HTTP) | UDP Port: 9000 (Echo Server)</p>
</body></html>""")


def log(message):
    """Logging dengan timestamp"""
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}", flush=True)


def get_content_type(filename):
    """Deteksi Content-Type berdasarkan ekstensi file"""
    ext = os.path.splitext(filename)[1].lower()
    types = {
        '.html': 'text/html',
        '.css': 'text/css',
        '.js': 'application/javascript',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.gif': 'image/gif',
        '.txt': 'text/plain'
    }
    return types.get(ext, 'application/octet-stream')


def handle_tcp_client(connectionSocket, addr):
    """Handler untuk request TCP (HTTP)"""
    start_time = time.time()
    client_ip, client_port = addr[0], addr[1]
    error_html = b"<html><head></head><body><h1>404 Not Found</h1></body></html>"
    
    try:
        connectionSocket.settimeout(10)
        message = connectionSocket.recv(4096).decode('utf-8', errors='ignore')
        
        if not message:
            return
        
        # Parse HTTP request
        parts = message.split('\n')[0].split()
        if len(parts) < 2:
            return
        
        method, filename = parts[0], parts[1]
        if filename == '/':
            filename = '/index.html'
        
        log(f"Request dari {client_ip}:{client_port} - {method} {filename}")
        
        # Resolve file path
        filepath = os.path.normpath(os.path.join(WEB_ROOT, filename.lstrip('/')))
        if not filepath.startswith(os.path.normpath(WEB_ROOT)):
            filepath = os.path.join(WEB_ROOT, 'index.html')
        
        # Handle GET request
        if method == 'GET' and os.path.exists(filepath) and os.path.isfile(filepath):
            with open(filepath, 'rb') as f:
                outputdata = f.read()
            content_type = get_content_type(filepath)
            response = f"HTTP/1.1 200 OK\r\nContent-Type: {content_type}\r\nContent-Length: {len(outputdata)}\r\nConnection: close\r\n\r\n"
            connectionSocket.send(response.encode() + outputdata)
            data_size, status = len(outputdata), "200 OK"
        else:
            response = f"HTTP/1.1 404 Not Found\r\nContent-Type: text/html\r\nContent-Length: {len(error_html)}\r\nConnection: close\r\n\r\n"
            connectionSocket.send(response.encode() + error_html)
            data_size, status = len(error_html), "404 Not Found"
        
        processing_time = (time.time() - start_time) * 1000
        log(f"Response: {filename} | {status} | {data_size} bytes | {processing_time:.2f} ms")
        
    except (IOError, TimeoutError) as e:
        connectionSocket.send(f"HTTP/1.1 404 Not Found\r\nContent-Type: text/html\r\nContent-Length: {len(error_html)}\r\nConnection: close\r\n\r\n".encode() + error_html)
        log(f"Error: {client_ip}:{client_port} - {type(e).__name__}")
    except Exception as e:
        log(f"Error: {client_ip}:{client_port} - {e}")
    finally:
        try:
            connectionSocket.close()
        except:
            pass


def tcp_server():
    """TCP Server - Single-thread acceptor, multi-thread worker"""
    serverSocket = socket(AF_INET, SOCK_STREAM)
    serverSocket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
    serverSocket.bind(('', TCP_PORT))
    serverSocket.listen(5)
    
    log(f"TCP Server: 0.0.0.0:{TCP_PORT} (Multi-Thread)")
    log("Ready to serve...")
    
    while True:
        try:
            connectionSocket, addr = serverSocket.accept()
            threading.Thread(target=handle_tcp_client, args=(connectionSocket, addr), daemon=True).start()
        except Exception as e:
            log(f"Error TCP Server: {e}")


def udp_server():
    """UDP Echo Server - untuk pengujian QoS (latency, jitter, packet loss)"""
    serverSocket = socket(AF_INET, SOCK_DGRAM)
    serverSocket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
    serverSocket.bind(('', UDP_PORT))
    
    log(f"UDP Server: 0.0.0.0:{UDP_PORT}")
    
    while True:
        try:
            serverSocket.settimeout(1.0)
            message, clientAddress = serverSocket.recvfrom(4096)
            serverSocket.sendto(message, clientAddress)  # Echo kembali
            log(f"UDP Echo: {clientAddress[0]}:{clientAddress[1]} | {len(message)} bytes")
        except TimeoutError:
            continue
        except Exception as e:
            log(f"Error UDP Server: {e}")


def main():
    """Main function"""
    log("=" * 50)
    log("WEB SERVER JARKOM - TUGAS BESAR")
    log(f"Web Root: {WEB_ROOT}")
    log("=" * 50)
    
    threading.Thread(target=tcp_server, daemon=True).start()
    threading.Thread(target=udp_server, daemon=True).start()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        log("\nMenghentikan server...")
        time.sleep(1)


if __name__ == '__main__':
    main()

