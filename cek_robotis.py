import os
import keyboard as kb
import cv2 as c
import numpy as np
import subprocess
import time
import serial.tools.list_ports


os.system("cls" if os.name == "nt" else "clear")
def cek_com_ports():
    # Mengambil daftar port yang terhubung
    ports = serial.tools.list_ports.comports()
    
    # Cek apakah ada port yang ditemukan
    if not ports:
        print("❌ Tidak ada perangkat COM/Serial yang terdeteksi.")
        return False

    print(f"✅ Ditemukan {len(ports)} perangkat aktif:\n")
    i = 1
    for port in ports:
        # port.device = Nama port (COM1, COM3, /dev/ttyUSB0, dll)
        # port.description = Nama perangkat (Arduino, USB Serial, dll)
        # port.hwid = ID Hardware (VID:PID)
        
        print(f"{i}.🔌 Port : {port.device} | Deskripsi  : {port.description}")
        i += 1
    return True




def open_robotis_ide():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    app_path = os.path.join(current_dir, "ROBOTIS\ROBOTIS_OpenCM.exe")
    sketch_path = os.path.join(current_dir, "RataroArduino_MulaiRekaman_Body\RataroArduino_MulaiRekaman_Body.ino")
    print("Mencoba membuka ROBOTIS IDE...")
    if os.path.exists(sketch_path):
        try:
            subprocess.Popen([app_path, sketch_path])
            print("✅ Perintah terkirim! Aplikasi sedang dibuka.")
        except FileNotFoundError:
            print("❌ Error: Aplikasi ROBOTIS_OpenCM.exe tidak ditemukan di path tersebut.")
        except Exception as e:
            print(f"❌ Terjadi error lain: {e}")
    else:
        print(f"❌ Error: File .ino tidak ditemukan:\n{sketch_path}")

cek = cek_com_ports()
if  cek:
    print("\nSilakan catat port COM/Serial yang digunakan oleh ROBOTIS OpenCM.")
    print("Sesuaikan port tersebut di dalam aplikasi ROBOTIS IDE nanti.\n")
    for i in range(5, 0, -1):
        # end='\r' membuat kursor kembali ke awal baris, menimpa teks sebelumnya
        # flush=True memastikan teks langsung muncul tanpa ditunda di buffer
        print(f"⏳ Membuka ROBOTIS IDE dalam {i} detik...   ", end='\r', flush=True)
        time.sleep(1)

    print("\n🚀 Meluncurkan aplikasi sekarang!")
    open_robotis_ide()
