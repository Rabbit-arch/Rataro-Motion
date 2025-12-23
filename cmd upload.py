# import subprocess
# import os
# import time
# import pyautogui

# app_path = r"C:\Users\YOGA\Downloads\App\ROBOTIS_OpenCM.exe"
# sketch_path = r"C:\Users\YOGA\Documents\IRIS 2025\TARI\Program Perekaman Full\RataroArduino_MulaiRekaman_Body\RataroArduino_MulaiRekaman_Body.ino"
# print("Mencoba membuka ROBOTIS IDE...")
# if os.path.exists(sketch_path):
#     try:
#         subprocess.Popen([app_path, sketch_path])
#         print("✅ Perintah terkirim! Aplikasi sedang dibuka.")
#         time.sleep(3) # 2. Tunggu aplikasi loading (misal 10 detik - sesuaikan dengan kecepatan PC)
#         print("Mengirim perintah upload...")
#         pyautogui.hotkey('ctrl', 'u') # 3. Kirim shortcut keyboard untuk upload (Biasanya Ctrl + U)
#         time.sleep(7)
#         print("Menutup aplikasi...")
#         pyautogui.hotkey('alt', 'f4')# 5. Tutup aplikasi (Alt + F4)
#     except FileNotFoundError:
#         print("❌ Error: Aplikasi ROBOTIS_OpenCM.exe tidak ditemukan di path tersebut.")
#     except Exception as e:
#         print(f"❌ Terjadi error lain: {e}")
# else:
#     print(f"❌ Error: File .ino tidak ditemukan:\n{sketch_path}")




import serial.tools.list_ports

def cek_com_ports():
    # Mengambil daftar port yang terhubung
    ports = serial.tools.list_ports.comports()
    
    # Cek apakah ada port yang ditemukan
    if not ports:
        print("❌ Tidak ada perangkat COM/Serial yang terdeteksi.")
        return

    print(f"✅ Ditemukan {len(ports)} perangkat aktif:\n")
    i = 1
    for port in ports:
        # port.device = Nama port (COM1, COM3, /dev/ttyUSB0, dll)
        # port.description = Nama perangkat (Arduino, USB Serial, dll)
        # port.hwid = ID Hardware (VID:PID)
        
        print(f"{i}.🔌 Port : {port.device} | Deskripsi  : {port.description}")
        i += 1

if __name__ == "__main__":
    cek_com_ports()




# import os
# import time
# import pyautogui

# # 1. Buka Aplikasi
# print("Membuka aplikasi...")
# os.startfile(r"C:\Users\YOGA\Downloads\App\ROBOTIS_OpenCM.exe")

# # 2. Tunggu aplikasi loading (misal 10 detik - sesuaikan dengan kecepatan PC)
# time.sleep(10)

# # 3. Kirim shortcut keyboard untuk upload (Biasanya Ctrl + U)
# print("Mengirim perintah upload...")
# pyautogui.hotkey('ctrl', 'u')

# # 4. Tunggu proses upload (misal 15 detik)
# time.sleep(15)

# # 5. Tutup aplikasi (Alt + F4)
# print("Menutup aplikasi...")
# pyautogui.hotkey('alt', 'f4')



# import subprocess
# import os

# app_path = r"C:\Users\YOGA\Downloads\App\ROBOTIS_OpenCM.exe"
# sketch_path = r"C:\Users\YOGA\Documents\IRIS 2025\TARI\Program Perekaman Full\RataroArduino_MulaiRekaman_Body\RataroArduino_MulaiRekaman_Body.ino"
# print("Mencoba membuka ROBOTIS IDE...")
# if os.path.exists(sketch_path):
#     try:
#         subprocess.Popen([app_path, sketch_path])
#         print("✅ Perintah terkirim! Aplikasi sedang dibuka.")
        
#     except FileNotFoundError:
#         print("❌ Error: Aplikasi ROBOTIS_OpenCM.exe tidak ditemukan di path tersebut.")
#     except Exception as e:
#         print(f"❌ Terjadi error lain: {e}")
# else:
#     print(f"❌ Error: File .ino tidak ditemukan:\n{sketch_path}")




# import subprocess
# import os

# # --- KONFIGURASI ---
# # 1. Sesuaikan PORT Anda (Cek di Device Manager)
# port = "COM21" 

# # 2. Masukkan FQBN yang Anda dapat dari langkah 'board listall' tadi
# # Kemungkinan besar adalah ini, tapi pastikan lagi lewat CMD:
# fqbn = "OpenCM904:OpenCM904:OpenCM904"

# # 3. Nama file .ino Anda
# sketch_path = r"C:\Users\YOGA\Documents\IRIS 2025\TARI\Program Perekaman Full\RataroArduino_MulaiRekaman_Body\RataroArduino_MulaiRekaman_Body.ino"  # Pastikan file ada di folder yang sama dengan script python ini

# # --- EKSEKUSI ---
# print(f"Sedang memproses {sketch_path} ke board {fqbn} di port {port}...")

# # Perintah untuk compile DAN upload
# command = [
#     "arduino-cli",
#     "compile",
#     "--upload",
#     "--port", port,
#     "--fqbn", fqbn,
#     sketch_path
# ]

# try:
#     # Menjalankan perintah
#     result = subprocess.run(command, capture_output=True, text=True)

#     # Cek hasil
#     if result.returncode == 0:
#         print("\n✅ SUKSES! Upload Berhasil.")
#         print(result.stdout)
#     else:
#         print("\n❌ GAGAL. Terjadi kesalahan:")
#         print(result.stderr) # Menampilkan pesan error detail

# except FileNotFoundError:
#     print("\n❌ Error: Program 'arduino-cli' tidak ditemukan.")
#     print("Pastikan arduino-cli sudah dimasukkan ke PATH environment variable Windows.")
