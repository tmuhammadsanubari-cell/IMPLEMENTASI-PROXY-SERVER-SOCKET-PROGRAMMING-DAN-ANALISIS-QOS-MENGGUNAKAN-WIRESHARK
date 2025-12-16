#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Client Application - Tugas Besar Jaringan Komputer
Fitur Tambahan: LOGGING KE FILE CSV (qos_results.csv)
"""

import socket
import time
import threading
import statistics
import csv
import os
import webbrowser
import tempfile
from datetime import datetime

# --- KONFIGURASI ---
TARGET_IP = '192.168.100.11' # Ganti sesuai IP Proxy/Server
TCP_PORT = 8080  # Port Proxy TCP (sesuai ketentuan)
UDP_PORT = 9090  # Port Proxy UDP (sesuai ketentuan) - GANTI KE 9000 jika langsung ke Web Server
BUFFER_SIZE = 4096
CSV_FILENAME = 'qos_results.csv'

def log(msg):
    print(f"[CLIENT] {msg}")

def save_to_csv(data_dict):
    """Menyimpan hasil tes ke file CSV"""
    file_exists = os.path.isfile(CSV_FILENAME)
    
    with open(CSV_FILENAME, mode='a', newline='') as file:
        fieldnames = ['Timestamp', 'Test_Type', 'Packet_Sent', 'Packet_Recv', 
                      'Packet_Loss_Percent', 'Avg_Latency_ms', 'Jitter_ms', 'Throughput_kbps']
        writer = csv.DictWriter(file, fieldnames=fieldnames)

        # Tulis header jika file baru dibuat
        if not file_exists:
            writer.writeheader()
        
        writer.writerow(data_dict)
    
    print(f"\n[INFO] Hasil pengujian berhasil disimpan ke '{CSV_FILENAME}'")

# ==========================================
# 1. FUNGSI HTTP REQUEST (TCP)
# ==========================================
def http_request_test(thread_id=1, save_log=True):
    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.settimeout(5)
        
        start_time = time.time()
        log(f"Thread-{thread_id}: Menghubungkan ke {TARGET_IP}:{TCP_PORT}...")
        
        client_socket.connect((TARGET_IP, TCP_PORT))
        request = f"GET /index.html HTTP/1.1\r\nHost: {TARGET_IP}\r\nConnection: close\r\n\r\n"
        client_socket.send(request.encode())
        
        response = b""
        while True:
            data = client_socket.recv(BUFFER_SIZE)
            if not data: break
            response += data
            
        end_time = time.time()
        duration = end_time - start_time
        
        # Hitung Throughput
        data_size_bits = len(response) * 8
        throughput_kbps = (data_size_bits / duration) / 1000 if duration > 0 else 0
        
        log(f"Thread-{thread_id}: Selesai. Throughput: {throughput_kbps:.2f} Kbps")
        client_socket.close()

        # Simpan ke CSV jika diminta
        if save_log:
            result = {
                'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'Test_Type': 'TCP_HTTP',
                'Packet_Sent': 1,
                'Packet_Recv': 1,
                'Packet_Loss_Percent': 0,
                'Avg_Latency_ms': duration * 1000,
                'Jitter_ms': 0,
                'Throughput_kbps': round(throughput_kbps, 2)
            }
            save_to_csv(result)
        
    except Exception as e:
        log(f"Thread-{thread_id} Error: {e}")


# ==========================================
# 1B. FUNGSI BROWSER MODE (Membuka HTML di Browser)
# ==========================================
def browser_mode():
    """
    Mengambil HTML dari Server dan membukanya di browser
    Sesuai ketentuan: Menjalankan HTML (Browser Mode)
    """
    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.settimeout(10)
        
        log(f"Mengambil HTML dari {TARGET_IP}:{TCP_PORT}...")
        
        client_socket.connect((TARGET_IP, TCP_PORT))
        request = f"GET /index.html HTTP/1.1\r\nHost: {TARGET_IP}\r\nConnection: close\r\n\r\n"
        client_socket.send(request.encode())
        
        response = b""
        while True:
            data = client_socket.recv(BUFFER_SIZE)
            if not data: break
            response += data
        
        client_socket.close()
        
        # Parse HTTP response - ambil body HTML (setelah header)
        # Cari posisi body HTML (setelah double CRLF) dalam format binary
        body_separator = b'\r\n\r\n'
        body_start = response.find(body_separator)
        if body_start == -1:
            body_separator = b'\n\n'
            body_start = response.find(body_separator)
        
        if body_start != -1:
            html_content_bytes = response[body_start + len(body_separator):]
            html_content = html_content_bytes.decode('utf-8', errors='ignore')
        else:
            # Jika tidak ada separator, coba decode langsung
            html_content = response.decode('utf-8', errors='ignore')
        
        # Simpan ke file temporary
        temp_file = os.path.join(tempfile.gettempdir(), 'jarkom_response.html')
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        log(f"HTML disimpan ke: {temp_file}")
        log("Membuka browser...")
        
        # Buka di browser default
        webbrowser.open(f'file://{temp_file}')
        
        log("Browser berhasil dibuka!")
        log("Catatan: File HTML tersimpan di temporary folder")
        
    except Exception as e:
        log(f"Error Browser Mode: {e}")


# ==========================================
# 2. FUNGSI QOS TEST (UDP)
# ==========================================
def udp_qos_test(packet_count=20):
    print(f"\n--- MEMULAI TEST UDP QoS ke {TARGET_IP}:{UDP_PORT} ---")

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    client_socket.settimeout(2.0)
    
    rtt_list = []
    lost_packets = 0
    start_total = time.time()
    
    for i in range(packet_count):
        seq_num = i + 1
        message = f"Ping-{seq_num}".encode()
        start_time = time.time()
        
        try:
            client_socket.sendto(message, (TARGET_IP, UDP_PORT))
            data, server = client_socket.recvfrom(BUFFER_SIZE)
            end_time = time.time()
            
            rtt = (end_time - start_time) * 1000
            rtt_list.append(rtt)
            print(f"Seq={seq_num} | RTT={rtt:.2f} ms")
            
        except socket.timeout:
            print(f"Seq={seq_num} | Request Timed Out")
            lost_packets += 1
        except Exception as e:
            print(f"Error: {e}")
        
        time.sleep(0.1)

    end_total = time.time()

    # --- HITUNG METRICS ---
    avg_latency = statistics.mean(rtt_list) if rtt_list else 0
    
    if len(rtt_list) > 1:
        diffs = [abs(rtt_list[j] - rtt_list[j-1]) for j in range(1, len(rtt_list))]
        jitter = statistics.mean(diffs)
    else:
        jitter = 0.0

    loss_percent = (lost_packets / packet_count) * 100
    
    # Hitung throughput kasar UDP (Packet size / Avg RTT)
    # Ini hanya estimasi sederhana untuk UDP ping
    total_data_bits = packet_count * 64 * 8 # Asumsi per paket ~64 bytes
    duration_total = end_total - start_total
    throughput_kbps = (total_data_bits / duration_total) / 1000 if duration_total > 0 else 0

    print("\n" + "="*40)
    print("HASIL ANALISIS QoS")
    print(f"Packet Loss    : {loss_percent:.2f}%")
    print(f"Avg Latency    : {avg_latency:.2f} ms")
    print(f"Jitter         : {jitter:.2f} ms")
    print("="*40)
    
    # SIMPAN KE CSV
    result = {
        'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'Test_Type': 'UDP_QoS',
        'Packet_Sent': packet_count,
        'Packet_Recv': packet_count - lost_packets,
        'Packet_Loss_Percent': round(loss_percent, 2),
        'Avg_Latency_ms': round(avg_latency, 2),
        'Jitter_ms': round(jitter, 2),
        'Throughput_kbps': round(throughput_kbps, 2)
    }
    save_to_csv(result)
    client_socket.close()

# ==========================================
# 3. MENU UTAMA
# ==========================================
def main():
    global TARGET_IP
    print("### CLIENT JARKOM + CSV LOGGER ###")
    user_ip = input(f"Masukkan IP Target (Default {TARGET_IP}): ")
    if user_ip: TARGET_IP = user_ip

    while True:
        print("\nPilih Mode Pengujian:")
        print("1. Single HTTP Request (TCP)")
        print("2. Multi-Client Simulation (TCP - 5 Thread)")
        print("3. UDP QoS Test (Latency, Jitter, Loss)")
        print("4. Browser Mode (Buka HTML di Browser)")
        print("5. Keluar")
        
        choice = input("Pilihan: ")
        
        if choice == '1':
            http_request_test()
        elif choice == '2':
            threads = []
            for i in range(5):
                t = threading.Thread(target=http_request_test, args=(i+1, False)) # False agar tidak spam CSV
                threads.append(t)
                t.start()
            for t in threads: t.join()
            print("Selesai.")
        elif choice == '3':
            try:
                count = int(input("Jml Paket (20): ") or 20)
                udp_qos_test(count)
            except: print("Input salah")
        elif choice == '4':
            browser_mode()
        elif choice == '5':
            break

if __name__ == '__main__':
    main()