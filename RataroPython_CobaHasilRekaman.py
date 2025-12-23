import subprocess
import os
import time
import pyautogui
import pygetwindow as gw
import pytesseract
import time
from PIL import Image
import uiautomation as auto
import signal
import re
import tkinter as tk
from tkinter import ttk, messagebox

# =======================================================================================
# UTILS & LOGIC
# =======================================================================================

def detect_done_ocr_narrow():
    windows = gw.getWindowsWithTitle('ROBOTIS OpenCM')
    if not windows:
        print("❌ Jendela Robotis OpenCM tidak ditemukan")
        return False
    
    win = windows[0]
    try:
        win.activate()
    except:
        pass # Abaikan error jika jendela sudah aktif
    
    time.sleep(0.5)
    x, y, w, h = win.left, win.top, win.width, win.height
    crop_height = 200 
    crop_y = y + h - crop_height
    region = (x, crop_y, w, crop_height)
    try:
        screenshot = pyautogui.screenshot(region=region)
        text = pytesseract.image_to_string(screenshot, config='--psm 6').strip()

        print(f"--- Teks terbaca di area bawah ---\n{text}\n----------------------------------")
        
        if "Done" in text:
            os.system('cls' if os.name == 'nt' else 'clear')
            print("✅ DETEKSI SUKSES via OCR (Area Bawah)")
            print("Upload selesai terdeteksi. Keluar dari loop.")
            return True
        
    except Exception as e:
        print(f"❌ Terjadi kesalahan saat OCR: {e}")
    
    return False


def open_robotis_ide():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    app_path = os.path.join(current_dir, "ROBOTIS\ROBOTIS_OpenCM.exe")
    sketch_path = os.path.join(current_dir, "RataroArduino_CobaHasilRekaman_Body\RataroArduino_CobaHasilRekaman_Body.ino")
    print("Mencoba membuka ROBOTIS IDE...")
    if os.path.exists(sketch_path):
        subprocess.Popen([app_path, sketch_path])
        print("✅ Perintah terkirim! Aplikasi sedang dibuka.")
        time.sleep(3)
        try:
            window = auto.WindowControl(RegexName=".*ROBOTIS OpenCM.*")
            window.SetFocus()
            pid = window.ProcessId
        except Exception as e:
            print(f"❌ Gagal menemukan jendela ROBOTIS OpenCM: {e}")
            exit()
        print("Mengirim perintah upload...")
        pyautogui.hotkey('ctrl', 'u') # 3. Kirim shortcut keyboard untuk upload (Biasanya Ctrl + U)
        for i in range(15): # Coba 20 kali
            if detect_done_ocr_narrow():
                break
            time.sleep(0.1) # Tunggu 3 detik sebelum coba lagi
        
        if detect_done_ocr_narrow() == False:
            os.kill(pid, signal.SIGTERM)
            os.system('cls' if os.name == 'nt' else 'clear')
            print("⏳ Waktu habis. Teks z'Done' tidak terdeteksi dalam waktu yang ditentukan.")
            print(" SILAHKAN SESUAIKAN KODE PADA ROBOTISOPENCM DENGAN MANUAL ")
            subprocess.Popen([app_path, sketch_path])
            # exit() # Jangan exit disini agar GUI tidak mati total jika dipanggil dari GUI
        else :
            print("Menutup aplikasi...")
            os.kill(pid, signal.SIGTERM) # 5. Tutup aplikasi (Alt + F4)

    else:
        print(f"❌ Error: File .ino tidak ditemukan:\n{sketch_path}")


def ModifMainLogic(target_file, nama_gerakan):
    # Format baris baru menggunakan macro SET_UJI_FRAME
    baris_baru  = f"    SET_UJI_FRAME({nama_gerakan});\n"
    baris_baru2 = f"        PrevGoalPos[i] = {nama_gerakan}[0][i];\n"
    baris_baru3 = f"    MotionPagePlay((word*){nama_gerakan}[0], 2000, 0);//Penanda1\n"
    try:
        # 1. BACA isi file "target_file"
        with open(target_file, 'r', encoding='utf-8') as file:
            lines = file.readlines()
        # 2. Cari baris yang ada kalimat "Frame_Uji = "
        for i, line in enumerate(lines):
            if "SET_UJI_FRAME(" in line:
                print(f"Mengganti baris di '{os.path.basename(target_file)}': {line.strip()}")
                # 3. Ganti baris tersebut dengan "baris_baru"
                lines[i] = baris_baru
                print(f"Menjadi: {baris_baru.strip()}")
                break

        for i, line2 in enumerate(lines):
            if "PrevGoalPos[i] = " in line2:
                print(f"Mengganti baris di '{os.path.basename(target_file)}': {line2.strip()}")
                # 3. Ganti baris tersebut dengan "baris_baru2"
                lines[i] = baris_baru2
                print(f"Menjadi: {baris_baru2.strip()}")
                break      
        
        for i, line3 in enumerate(lines):
            if "//Penanda1" in line3:
                print(f"Mengganti baris di '{os.path.basename(target_file)}': {line3.strip()}")
                # 3. Ganti baris tersebut dengan "baris_baru3"
                lines[i] = baris_baru3
                print(f"Menjadi: {baris_baru3.strip()}")        
                break

        # Tulis kembali semua baris ke file
        with open(target_file, 'w', encoding='utf-8') as file:
            file.writelines(lines)
        return True
        
    except Exception as e:
        print(f"❌ Gagal memodifikasi file: {e}")
        return False

def get_available_frames(file_path):
    frames = []
    if not os.path.exists(file_path):
        return frames
        
    with open(file_path, 'r', encoding='utf-8') as file_read:
        content = file_read.read()
        # Menggunakan REGEX agar lebih fleksibel terhadap spasi dan baris baru
        # Mencari pola: const word <NAMA>[][29] =
        matches = re.findall(r'const\s+word\s+(\w+)\s*\[\s*\]\s*\[\s*\d+\s*\]\s*=', content)
        frames = matches
    return frames

def delete_frame_from_ino(file_path, frame_name):
    """Menghapus blok const word frame_name[][29] = { ... }; dari file Arduino"""
    if not os.path.exists(file_path):
        return False
        
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Regex yang mencocokkan:
        # const word <frame_name>[][29] = { ... };
        # Flags: DOTALL agar (.) mencocokkan newline
        pattern = re.compile(rf'const\s+word\s+{re.escape(frame_name)}\s*\[\s*\]\s*\[\s*\d+\s*\]\s*=\s*\{{.*?\}};\s*', re.DOTALL)
        
        new_content, count = pattern.subn('', content)
        
        if count > 0:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            return True
        else:
            print("Pola tidak ditemukan via Regex.")
            return False
            
    except Exception as e:
        print(f"Error deleting frame: {e}")
        return False

# =======================================================================================
# CLI MODE
# =======================================================================================
def run_cli():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    file_frame = os.path.join(current_dir, "RataroArduino_CobaHasilRekaman_Body\RataroArduino_CobaHasilRekaman_Body.ino")
    main_file =  os.path.join(current_dir, "RataroArduino_CobaHasilRekaman_Body\main_Logic.ino")

    frame = get_available_frames(file_frame)
    os.system('cls' if os.name == 'nt' else 'clear')
    print("Daftar frame yang ada:")
    
    if not frame:
        print("❌ Tidak ada frame ditemukan (Cek format file Arduino).")
    
    for i, nama in enumerate(frame):
        print(f" {i+1}. {nama}")

    print (f"\n=========================>")
    
    nama_frame = input("===> Masukkan nomor urutan frame yang ingin dimainkan: ")
    try:
        index = int(nama_frame) - 1
        if 0 <= index < len(frame):
            selected_frame = frame[index]
            print(f"Memainkan frame : '{selected_frame}'")
            ModifMainLogic(main_file, selected_frame)
            open_robotis_ide()
        else:
            print("Nomor urutan frame tidak valid.")
    except ValueError:
        print("Input harus berupa nomor urutan frame.")
    
    print(f"Selesai")

# =======================================================================================
# GUI MODE
# =======================================================================================
class PlayerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RATARO REPLAY STUDIO")
        self.geometry("450x400")
        self.configure(bg="#121212")
        
        # Center Window
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x_cordinate = int((screen_width/2) - (450/2))
        y_cordinate = int((screen_height/2) - (400/2))
        self.geometry("{}x{}+{}+{}".format(450, 400, x_cordinate, y_cordinate))

        # --- STYLE ---
        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.style.configure("TLabel", background="#121212", foreground="#E0E0E0", font=("Times New Roman", 12))
        self.style.configure("TButton", background="#222831", foreground="#00ADB5", font=("Times New Roman", 12, "bold"), padding=10)
        self.style.map("TButton", background=[('active', '#393E46')])
        self.style.configure("TCombobox", fieldbackground="#333", background="#333", foreground="white", arrowcolor="white", font=("Times New Roman", 12))

        # --- DATA ---
        current_dir = os.path.dirname(os.path.abspath(__file__))
        self.file_frame = os.path.join(current_dir, "RataroArduino_CobaHasilRekaman_Body\RataroArduino_CobaHasilRekaman_Body.ino")
        self.main_file =  os.path.join(current_dir, "RataroArduino_CobaHasilRekaman_Body\main_Logic.ino")
        self.frames = get_available_frames(self.file_frame)

        # --- WIDGETS ---
        
        # Header
        lbl_title = tk.Label(self, text="RATARO PLAYER", font=("Times New Roman", 20, "bold"), bg="#121212", fg="#00ADB5")
        lbl_title.pack(pady=(30, 5))
        
        self.lbl_avail = tk.Label(self, text=f"Ditemukan {len(self.frames)} Sequence", font=("Times New Roman", 10, "italic"), bg="#121212", fg="#777")
        self.lbl_avail.pack(pady=(0, 20))

        # Input Frame
        frame_input = tk.Frame(self, bg="#121212")
        frame_input.pack(fill="x", padx=40)
        
        tk.Label(frame_input, text="Pilih / Masukkan Nama Rekaman:", bg="#121212", fg="white", font=("Times New Roman", 11)).pack(anchor="w")
        
        self.combo_frames = ttk.Combobox(frame_input, values=self.frames)
        self.combo_frames.pack(fill="x", pady=5, ipady=3)
        if self.frames:
            self.combo_frames.current(0)

        # Action Button
        btn_frame = tk.Frame(self, bg="#121212")
        btn_frame.pack(fill="x", padx=40, pady=30)

        btn_play = ttk.Button(btn_frame, text="▶ PLAY ON ROBOT", command=self.on_play)
        btn_play.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        btn_del = tk.Button(btn_frame, text="🗑️ HAPUS", bg="#FF5555", fg="white", font=("Times New Roman", 10, "bold"), bd=0, command=self.on_delete)
        btn_del.pack(side="right", fill="y", padx=(5, 0))
        
        # Footer
        tk.Label(self, text="Pastikan Robotis OpenCM tertutup sebelum Play", bg="#121212", fg="#555", font=("Arial", 8)).pack(side="bottom", pady=10)

    def on_delete(self):
        selected = self.combo_frames.get()
        if not selected: return
        
        if messagebox.askyesno("Hapus Gerakan", f"Apakah anda yakin ingin MENGHAPUS permanen gerakan '{selected}'?\n\nData di file Arduino akan hilang!"):
            success = delete_frame_from_ino(self.file_frame, selected)
            if success:
                messagebox.showinfo("Sukses", f"Gerakan '{selected}' berhasil dihapus.")
                # Refresh list
                self.frames = get_available_frames(self.file_frame)
                self.combo_frames['values'] = self.frames
                if self.frames: self.combo_frames.current(0)
                else: self.combo_frames.set('')
                self.lbl_avail.configure(text=f"Ditemukan {len(self.frames)} Sequence")
            else:
                messagebox.showerror("Gagal", "Gagal menghapus frame (mungkin format tidak cocok/regex miss).")

    def on_play(self):
        selected_frame = self.combo_frames.get()
        if not selected_frame:
            messagebox.showwarning("Peringatan", "Silakan pilih atau masukkan nama frame!")
            return
            
        # Verify if frame exists (optional warn, but allow custom input)
        if selected_frame not in self.frames:
            msg = f"Frame '{selected_frame}' tidak ada di daftar library. Lanjutkan?"
            if not messagebox.askyesno("Konfirmasi", msg):
                return

        self.destroy() # Close GUI logic
        
        print(f"Memproses: {selected_frame}...")
        success = ModifMainLogic(self.main_file, selected_frame)
        if success:
            open_robotis_ide()
        else:
            print("Gagal memodifikasi logic.")

def run_gui():
    app = PlayerApp()
    app.mainloop()

# =======================================================================================
# MAIN ENTRY
# =======================================================================================
if __name__ == "__main__":
    os.system('cls' if os.name == 'nt' else 'clear')
    print("========================================")
    print("   RATARO REPLAY STUDIO v2.0            ")
    print("========================================")
    print("[1] CLI Mode (Terminal)")
    print("[2] GUI Mode (Window)")
    print("========================================")
    
    choice = input("Pilih Mode (1/2): ")
    
    if choice == '1':
        run_cli()
    else:
        print("Membuka GUI...")
        run_gui()
