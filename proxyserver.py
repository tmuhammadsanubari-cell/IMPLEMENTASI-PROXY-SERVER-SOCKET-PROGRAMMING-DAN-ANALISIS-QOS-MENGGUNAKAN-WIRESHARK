#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Proxy Server - Versi Multi-Laptop
Laptop 2 (Proxy) bertugas meneruskan traffic dari Laptop 3 (Client) ke Laptop 1 (Server).
Mendukung TCP (HTTP) dan UDP (QoS Test)
"""

import socket
import threading
import sys
from datetime import datetime

# --- KONFIGURASI PENTING (WAJIB DIISI) ---

# 1. Masukkan IP Address Laptop 1 (Tempat Webserver berjalan)
# Contoh: '192.168.1.10' (Cek IP Laptop 1 dengan 'ipconfig' atau 'ifconfig')
TARGET_HOST = '192.168.100.33'  # <--- GANTI INI DENGAN IP LAPTOP 1

# 2. Port Webserver (Sesuai webserver.py)
TARGET_TCP_PORT = 8000
TARGET_UDP_PORT = 9000

# 3. Port Proxy (Port yang akan dihubungi Client)
PROXY_TCP_PORT = 8080  # Sesuai ketentuan tugas
PROXY_UDP_PORT = 9090  # Sesuai ketentuan tugas

# Buffer size
BUFFER_SIZE = 4096

def log(message):
    """Mencetak log agar aktivitas terlihat di terminal"""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] [PROXY] {message}", flush=True)
    sys.stdout.flush()  # Force flush untuk memastikan output langsung muncul

def handle_tcp_client(client_socket, client_addr):
    """
    Handler untuk TCP (HTTP) - meneruskan request dari Client ke Web Server
    """
    log(f"[TCP] [THREAD] Handler dimulai untuk {client_addr[0]}:{client_addr[1]}")
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.settimeout(10)  # Timeout 10 detik
    
    try:
        # 1. Terima Request dari Client (Laptop 3)
        log(f"[TCP] [THREAD] Menunggu data dari Client {client_addr[0]}:{client_addr[1]}...")
        request = client_socket.recv(BUFFER_SIZE)
        if not request:
            log(f"[TCP] [THREAD] Request kosong dari {client_addr[0]}:{client_addr[1]}")
            return

        log(f"[TCP] --> Menerima request dari Client {client_addr[0]}:{client_addr[1]} ({len(request)} bytes)")
        
        # 2. Hubungkan Proxy ke Web Server (Laptop 1)
        log(f"[TCP] [THREAD] Menghubungkan ke Web Server {TARGET_HOST}:{TARGET_TCP_PORT}...")
        try:
            server_socket.connect((TARGET_HOST, TARGET_TCP_PORT))
            log(f"[TCP] [THREAD] Terhubung ke Web Server!")
        except OSError as e:
            log(f"[TCP] ERROR: Tidak bisa menghubungi Web Server di {TARGET_HOST}:{TARGET_TCP_PORT}")
            log(f"[TCP] Error detail: {e}")
            log(f"[TCP] Pastikan Laptop 1 nyala dan firewall tidak memblokir port {TARGET_TCP_PORT}")
            error_response = b"HTTP/1.1 502 Bad Gateway\r\n\r\n"
            client_socket.send(error_response)
            client_socket.close()
            return

        # 3. Teruskan Request Client -> ke Server
        log(f"[TCP] [THREAD] Meneruskan request ke Web Server...")
        server_socket.send(request)
        
        # 4. Terima Response Server -> Balik ke Client
        log(f"[TCP] [THREAD] Menerima response dari Web Server...")
        data_size = 0
        while True:
            response = server_socket.recv(BUFFER_SIZE)
            if len(response) > 0:
                client_socket.send(response)
                data_size += len(response)
            else:
                break
                
        log(f"[TCP] <-- Sukses meneruskan {data_size} bytes ke Client {client_addr[0]}")
        log(f"[TCP] [THREAD] Handler selesai untuk {client_addr[0]}:{client_addr[1]}")

    except socket.timeout:
        log(f"[TCP] Timeout saat menghubungi Web Server")
        log(f"[TCP] [THREAD] Timeout untuk {client_addr[0]}:{client_addr[1]}")
        try:
            error_response = b"HTTP/1.1 504 Gateway Timeout\r\n\r\n"
            client_socket.send(error_response)
        except Exception as e:
            log(f"[TCP] Error mengirim timeout response: {e}")
    except Exception as e:
        log(f"[TCP] Error handling client {client_addr[0]}:{client_addr[1]}: {type(e).__name__}: {e}")
        import traceback
        log(f"[TCP] Traceback: {traceback.format_exc()}")
    
    finally:
        # Tutup koneksi
        try:
            client_socket.close()
            server_socket.close()
        except:
            pass


def handle_udp_proxy():
    """
    Handler untuk UDP - meneruskan datagram dari Client ke Web Server (Echo Server)
    Sesuai ketentuan: Proxy hanya meneruskan tanpa retransmission
    """
    proxy_udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    proxy_udp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    proxy_udp.settimeout(2.0)  # Timeout untuk mencegah blocking
    
    try:
        proxy_udp.bind(('0.0.0.0', PROXY_UDP_PORT))
        log(f"[UDP] Proxy UDP listening on 0.0.0.0:{PROXY_UDP_PORT}")
        log(f"[UDP] Target Web Server UDP: {TARGET_HOST}:{TARGET_UDP_PORT}")
        log(f"[UDP] Menunggu datagram dari Client...")
    except Exception as e:
        log(f"[UDP] Gagal bind port {PROXY_UDP_PORT}: {e}")
        return
    
    while True:
        try:
            # Terima datagram dari Client
            data, client_addr = proxy_udp.recvfrom(BUFFER_SIZE)
            
            log(f"[UDP] *** Datagram diterima dari {client_addr[0]}:{client_addr[1]} ***")
            log(f"[UDP] --> Menerima {len(data)} bytes dari Client {client_addr[0]}:{client_addr[1]}")
            
            # Teruskan ke Web Server
            try:
                proxy_udp.sendto(data, (TARGET_HOST, TARGET_UDP_PORT))
                
                # Terima echo dari Web Server (dengan timeout)
                try:
                    response, server_addr = proxy_udp.recvfrom(BUFFER_SIZE)
                    
                    # Teruskan echo ke Client
                    proxy_udp.sendto(response, client_addr)
                    
                    log(f"[UDP] <-- Meneruskan echo {len(response)} bytes ke Client {client_addr[0]}")
                except socket.timeout:
                    log(f"[UDP] Timeout: Tidak menerima echo dari Web Server untuk Client {client_addr[0]}")
                    # Tidak mengirim error ke client, biarkan client timeout sendiri
                
            except Exception as e:
                log(f"[UDP] Error saat meneruskan ke Web Server: {e}")
                
        except socket.timeout:
            # Timeout saat menunggu dari client, lanjut loop
            continue
        except Exception as e:
            log(f"[UDP] Error: {e}")

def start_tcp_proxy():
    """Menjalankan TCP Proxy Server"""
    proxy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    proxy.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        # PENTING: Gunakan '0.0.0.0' agar bisa diakses oleh Laptop Lain (Laptop 3)
        # Jika pakai 'localhost', Laptop 3 tidak akan bisa connect.
        proxy.bind(('0.0.0.0', PROXY_TCP_PORT))
    except Exception as e:
        log(f"[TCP] Gagal bind port {PROXY_TCP_PORT}: {e}")
        sys.exit(1)

    proxy.listen(5)
    
    log("="*60)
    log(f"[TCP] PROXY TCP BERJALAN DI PORT {PROXY_TCP_PORT}")
    log(f"[TCP] Target Webserver: {TARGET_HOST}:{TARGET_TCP_PORT}")
    log(f"[TCP] Menunggu koneksi dari Client...")
    log("="*60)

    while True:
        try:
            log(f"[TCP] [ACCEPT] Menunggu koneksi baru...")
            client_socket, addr = proxy.accept()
            log(f"[TCP] *** Koneksi baru diterima dari {addr[0]}:{addr[1]} ***")
            # Multi-thread agar bisa melayani client tanpa blocking
            client_thread = threading.Thread(
                target=handle_tcp_client,
                args=(client_socket, addr),
                daemon=True
            )
            client_thread.start()
            log(f"[TCP] [ACCEPT] Thread baru dimulai untuk {addr[0]}:{addr[1]}")
        except KeyboardInterrupt:
            log("[TCP] Mematikan TCP Proxy Server...")
            proxy.close()
            break
        except Exception as e:
            log(f"[TCP] Error accept: {e}")


def main():
    """Main function - menjalankan TCP dan UDP proxy"""
    log("="*60)
    log("PROXY SERVER JARKOM - TUGAS BESAR")
    log(f"Target Web Server: {TARGET_HOST}")
    log(f"TCP: Port {PROXY_TCP_PORT} -> {TARGET_HOST}:{TARGET_TCP_PORT}")
    log(f"UDP: Port {PROXY_UDP_PORT} -> {TARGET_HOST}:{TARGET_UDP_PORT}")
    log("="*60)
    
    # Jalankan TCP Proxy di thread terpisah
    tcp_thread = threading.Thread(target=start_tcp_proxy, daemon=True)
    tcp_thread.start()
    
    # Jalankan UDP Proxy di thread terpisah
    udp_thread = threading.Thread(target=handle_udp_proxy, daemon=True)
    udp_thread.start()
    
    try:
        # Keep main thread alive
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        log("\nMematikan Proxy Server...")
        sys.exit(0)


if __name__ == '__main__':
    main()