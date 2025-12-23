import serial
import os
import keyboard as kb
import cv2 as c
import numpy as np
from scipy.interpolate import CubicSpline # SMART SMOOTHING
import subprocess
import time
import pyautogui
import serial.tools.list_ports
import time
import signal
import uiautomation as auto
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading
import json  # ADDED FOR PROJECT SAVING
from CORE import canvas as cnvs

# =======================================================================================
# KONFIGURASI SERVO GROUP (MASKING)
# =======================================================================================

GROUPS = {
    "FULL BODY": list(range(29)),
    "TANGAN KANAN": [15, 17, 19, 21, 23, 25],
    "TANGAN KIRI": [14, 16, 18, 20, 22, 24],
    "KAKI KANAN": [0, 2, 4, 6, 8, 10],
    "KAKI KIRI": [1, 3, 5, 7, 9, 11],
    "PINGGANG": [12, 13],
    "LEHER": [26, 27, 28]
}

JUMLAH_SERVO = 29

# ANSI COLORS FOR CLI
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

class MotionRecorder:
    def __init__(self, base_path, fps=15):
        self.base_path = os.path.dirname(os.path.abspath(base_path)) # Directory for JSONs
        self.ino_path = base_path # Full path to .ino
        self.fps = fps
        self.interval = 1.0 / fps
        self.timeline = [] 
        self.timestamps = [] 
        self.is_recording = False
        self.start_time = 0
        self.mode_name = "FULL BODY"
        self.active_indices = GROUPS["FULL BODY"]
        self.project_name = "untitled"
        self.locked_pose = None
        self.last_recorded_pose = None
        self.threshold = 1

    def set_mode(self, mode_name):
        if mode_name in GROUPS:
            self.mode_name = mode_name
            self.active_indices = GROUPS[mode_name]
            print(f"{Colors.CYAN}✅ Mode Rekam diubah ke: {self.mode_name}{Colors.ENDC}")
            
    def start_recording(self, project_name):
        self.project_name = project_name
        self.is_recording = True
        self.start_time = time.time()
        self.locked_pose = None 
        self.last_recorded_pose = None
        self.timestamps = [] 
        print(f"{Colors.FAIL}⏺️ MEREKAM LAYER... Mode: {self.mode_name} | Project: {self.project_name}{Colors.ENDC}")

    def stop_recording(self):
        self.is_recording = False
        print(f"{Colors.GREEN}⏹️ Rekaman Selesai. Buffer: {len(self.timeline)} frames in memory.{Colors.ENDC}")

    def clear(self):
        self.timeline = []
        self.timestamps = []
        print(f"{Colors.WARNING}🧹 Buffer Cleared.{Colors.ENDC}")

    def update(self, current_servo_values):
        if not self.is_recording:
            return

        current_time = time.time()
        if hasattr(self, 'last_check_time') and (current_time - self.last_check_time < 0.1):
            return
        self.last_check_time = current_time

        # 1. Capture Lock Pose
        if self.locked_pose is None:
            self.locked_pose = list(current_servo_values)
            self.last_recorded_pose = list(current_servo_values)
            self.timeline.append(self.locked_pose[:])
            self.timestamps.append(0.0)
            print(f"🔒 Posisi awal dikunci & Frame 1 disimpan.")
            return

        # 2. Motion Detection
        is_moving = False
        max_diff = 0
        new_frame = self.locked_pose[:] 
        
        for idx in self.active_indices:
            val = current_servo_values[idx]
            new_frame[idx] = val
            diff = abs(val - self.last_recorded_pose[idx])
            if diff > max_diff: max_diff = diff
            
        # 3. Save if moved
        if max_diff > self.threshold:
            self.timeline.append(new_frame)
            self.timestamps.append(current_time - self.start_time)
            self.last_recorded_pose = new_frame[:]

    # =======================================================================
    # MULTI-TRACK LAYERING LOGIC
    # =======================================================================
    
    def get_json_path(self):
        filename = f"{self.project_name}.json"
        return os.path.join(self.base_path, filename)

    def load_project_master(self):
        """Load Data Master dari JSON jika ada"""
        json_path = self.get_json_path()
        if os.path.exists(json_path):
            try:
                with open(json_path, 'r') as f:
                    data = json.load(f)
                print(f"{Colors.BLUE}📂 Project ditemukan: {json_path} (Frames: {len(data['frames'])}){Colors.ENDC}")
                return np.array(data['frames']), np.array(data['durations'])
            except Exception as e:
                print(f"⚠️ Gagal load JSON: {e}")
                return None, None
        return None, None

    def resize_array(self, data, target_length):
        """Helper: Resize array 2D ke target_length pakai Linear Interpolation (Efficient for stretching)"""
        current_len = len(data)
        if current_len == target_length:
            return data
            
        # print(f"🔄 Resizing Layer: {current_len} -> {target_length}")
        x_old = np.linspace(0, 1, current_len)
        x_new = np.linspace(0, 1, target_length)
        
        # Interpolasi per kolom servo (Linear cukup untuk scaling durasi)
        new_data = np.zeros((target_length, data.shape[1]), dtype=int)
        for i in range(data.shape[1]):
            # np.interp is faster and sufficient for linear stretching
            new_data[:, i] = np.interp(x_new, x_old, data[:, i])
            
        return new_data

    def save_layer(self):
        if not self.timeline:
            print("⚠️ Buffer kosong.")
            return

        print(f"💾 Saving Layer to Project: {self.project_name}...")
        
        # --- 1. FORCED SMOOTHING (UPSAMPLING 5x) ---
        raw_data = np.array(self.timeline)
        raw_len = len(raw_data)
        
        # Target length = 5x raw length (Forced Smoothing)
        target_len = raw_len * 5
        
        # Create Smooth Time Axis
        x_old = np.linspace(0, 1, raw_len)
        x_new = np.linspace(0, 1, target_len)
        
        print(f"✨ Smoothing: {raw_len} -> {target_len} frames (Cubic Spline)")
        
        layer_data = np.zeros((target_len, raw_data.shape[1]), dtype=int)
        for i in range(raw_data.shape[1]):
            # Use CubicSpline for organic motion smoothing
            try:
                cs = CubicSpline(x_old, raw_data[:, i], bc_type='clamped')
                layer_data[:, i] = np.round(cs(x_new)).astype(int)
            except:
                # Fallback to linear if spline fails (usually too few points)
                layer_data[:, i] = np.interp(x_new, x_old, raw_data[:, i])

        # Calculate default duration per frame (roughly maintain total speed)
        # Assuming original fps=15 -> ~66ms/frame
        # New duration should be Total Time / New Length
        if self.timestamps:
            total_dur = self.timestamps[-1]
            new_dt = int((total_dur / target_len) * 1000)
            if new_dt < 10: new_dt = 10 # Minimum safe delay
        else:
            new_dt = 40 # Default approx 25fps equivalent if time missing
            
        layer_durations = np.full(target_len, new_dt, dtype=int)
        
        # --- 2. SAFETY CLIPPING (HARDWARE LIMITS) ---
        # Index 0-15: XM430 (0-4095)
        layer_data[:, 0:16] = np.clip(layer_data[:, 0:16], 0, 4095)
        # Index 16-28: XL-320 (0-1023)
        layer_data[:, 16:29] = np.clip(layer_data[:, 16:29], 0, 1023)
        print("🛡️ Safety Clipping Applied.")
        
        # --- 3. LOAD & SMART MERGE ---
        master_frames, master_durations = self.load_project_master()
        
        if master_frames is None:
            # First Layer becomes Master
            final_frames = layer_data
            final_durations = layer_durations
            print(f"{Colors.GREEN}🆕 New Master Created ({len(final_frames)} frames).{Colors.ENDC}")
        else:
            # MERGING LOGIC: Auto-Stretch to Longest
            len_master = len(master_frames)
            len_layer = len(layer_data)
            max_len = max(len_master, len_layer)
            
            print(f"🧬 MERGING: Master({len_master}) vs Layer({len_layer}) -> Target({max_len})")
            
            # A. Resize Master if shorter
            if len_master < max_len:
                master_frames = self.resize_array(master_frames, max_len)
                # Recalculate duration to maintain total time
                total_ms = np.sum(master_durations)
                new_dt_m = max(10, int(total_ms / max_len))
                master_durations = np.full(max_len, new_dt_m, dtype=int)
                
            # B. Resize New Layer if shorter
            if len_layer < max_len:
                layer_data = self.resize_array(layer_data, max_len)
                
            # C. INJECTION (Overwrite Columns)
            # Base is Master
            final_frames = master_frames.copy()
            final_durations = master_durations # Duration follows Master
            
            print(f"💉 Injecting columns {self.active_indices}...")
            for idx in self.active_indices:
                final_frames[:, idx] = layer_data[:, idx]

        # --- 4. SAVE JSON & ARDUINO ---
        json_content = {
            "project_name": self.project_name,
            "frames": final_frames.tolist(),
            "durations": final_durations.tolist()
        }
        with open(self.get_json_path(), 'w') as f:
            json.dump(json_content, f)
            print(f"{Colors.GREEN}💾 Project JSON Updated!{Colors.ENDC}")
            
        self.export_to_ino(final_frames, final_durations)
        self.clear()

    def export_to_ino(self, frames, durations):
        print(f"📦 Exporting to .ino: {self.ino_path}")
        header = f"const word {self.project_name}[][30] =" 
        
        with open(self.ino_path, 'a') as f:
            f.write(f"\n// Project: {self.project_name} | Frames: {len(frames)} | Merged: Yes\n")
            f.write(f"{header}\n{{\n")
            for i, frame in enumerate(frames):
                dur_val = durations[i]
                line_str = ", ".join(map(str, frame))
                f.write(f"  {{{line_str}, {dur_val}}},\n")
            f.write("};\n\n")
        print(f"{Colors.GREEN}✅ SUCCESS: Data appended to Arduino Sketch.{Colors.ENDC}")

# =======================================================================================
# UTILS
# =======================================================================================
def clear_screen():
    if os.name == 'nt': os.system("cls")
    else: os.system("clear")

def get_com_ports():
    return [port.device for port in serial.tools.list_ports.comports()]

def clean_temp_loop(stop_event):
    """Thread function to aggressively clean desktop.ini"""
    temp_dir = os.environ.get('TEMP')
    if not temp_dir: return
    
    # print(f"{Colors.WARNING}🛡️ Temp Guard Active: Scanning {temp_dir} for desktop.ini...{Colors.ENDC}")
    
    while not stop_event.is_set():
        try:
            for item in os.listdir(temp_dir):
                # Target specifically Arduino/Robotis build folders
                if item.startswith("build") and item.endswith(".tmp"):
                    folder_path = os.path.join(temp_dir, item)
                    target_file = os.path.join(folder_path, "desktop.ini")
                    
                    if os.path.exists(target_file):
                        try:
                            # Try to change attributes to normal first just in case
                            os.chmod(target_file, 0o777) 
                            os.remove(target_file)
                            print(f"{Colors.GREEN}🛡️ Guard Removed: {target_file}{Colors.ENDC}")
                        except: pass
        except: pass
        time.sleep(0.5) # Check every 0.5s

def _run_reset_script(base_dir):
    """Menjalankan script reset_robotis.py jika terjadi error"""
    reset_script = os.path.join(base_dir, "ROBOTIS", "reset_robotis.py")
    if os.path.exists(reset_script):
        print(f"{Colors.WARNING}⚠️ Error detected! Initiating Auto-Recovery...{Colors.ENDC}")
        print(f"{Colors.WARNING}Running Cleanup Script: {reset_script}{Colors.ENDC}")
        try:
            # Run cleanup
            subprocess.run(["python", reset_script], check=True)
            time.sleep(2) # Wait for file ops to settle
        except Exception as e:
            print(f"Reset script error: {e}")
    else:
        print("Script reset tidak ditemukan.")

def _try_auto_upload(base_dir):
    """Mencoba melakukan auto-upload, return True jika berhasil (tidak crash)"""
    app_path = os.path.join(base_dir, "ROBOTIS", "ROBOTIS_OpenCM.exe")
    sketch_path = os.path.join(base_dir, "RataroArduino_MulaiRekaman_Body", "RataroArduino_MulaiRekaman_Body.ino")
    
    # Kill existing process
    for window in auto.GetRootControl().GetChildren():
        if "ROBOTIS OpenCM" in window.Name:
            try:
                pid = window.ProcessId
                os.kill(pid, signal.SIGTERM)
                time.sleep(1)
            except: pass
            
    if not os.path.exists(sketch_path):
        print(f"❌ Error: File .ino tidak ditemukan:\n{sketch_path}")
        return False
        
    try:
        proc = subprocess.Popen([app_path, sketch_path])
        time.sleep(5) # Give time to open
        
        window = auto.WindowControl(RegexName=".*ROBOTIS OpenCM.*")
        if not window.Exists(3, 1):
             print(f"{Colors.FAIL}Window OpenCM tidak muncul.{Colors.ENDC}")
             return False
             
        window.SetFocus()
        pid = window.ProcessId
        
        print("Mengirim perintah Upload (Ctrl+U)...")
        pyautogui.hotkey('ctrl', 'u')
        
        # Wait for completion logic
        for i in range(200): # Increased timeout logic
            if cnvs.detect_done_ocr_narrow(): break
            elif cnvs.detect_done_ocr_narrow() == 11: break
            time.sleep(0.1)
            
        # Kill process after assumption of success or timeout completion
        os.kill(pid, signal.SIGTERM)
        return True
        
    except Exception as e:
        print(f"Auto-upload exception: {e}")
        try: os.kill(pid, signal.SIGTERM) 
        except: pass
        return False

def _manual_upload_fallback(base_dir):
    """Fallback ke mode manual jika auto-upload gagal terus"""
    app_path = os.path.join(base_dir, "ROBOTIS", "ROBOTIS_OpenCM.exe")
    sketch_path = os.path.join(base_dir, "RataroArduino_MulaiRekaman_Body", "RataroArduino_MulaiRekaman_Body.ino")
    
    print(f"{Colors.FAIL}❌ Auto-Upload gagal total.{Colors.ENDC}")
    print(f"{Colors.CYAN}➡️ Membuka Mode Manual... Silakan Upload sendiri.{Colors.ENDC}")
    
    if os.path.exists(sketch_path):
        subprocess.Popen([app_path, sketch_path])
        
        # GUI Feedback box hack for CLI/GUI hybrid
        try:
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            messagebox.showwarning("Manual Mode Required", 
                "Sistem gagal melakukan Auto-Upload sebanyak 2x.\n\n"
                "1. Jendela OpenCM akan terbuka.\n"
                "2. Klik tombol Upload (panah kanan) secara manual.\n"
                "3. Setelah selesai, tutup jendela OpenCM.\n"
                "4. Klik OK pada pesan ini untuk melanjutkan program."
            )
            root.destroy()
        except:
             input("Tekan Enter jika sudah selesai upload manual...")
    else:
        print("Sketch file missing.")

def open_robotis_ide():
    # Only run logic once if possible
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    # --- START TEMP CLEANER GUARD ---
    stop_cleaner = threading.Event()
    cleaner_thread = threading.Thread(target=clean_temp_loop, args=(stop_cleaner,), daemon=True)
    cleaner_thread.start()
    # --------------------------------
    
    print(f"{Colors.HEADER}Mengecek & Mencoba Auto-Upload ke ROBOTIS OpenCM...{Colors.ENDC}")
    
    # ATTEMPT 1
    if not _try_auto_upload(current_dir):
        # IF FAIL -> RESET & RETRY
        _run_reset_script(current_dir)
        
        print(f"{Colors.HEADER}Mencoba Upload Ulang (Attempt 2)...{Colors.ENDC}")
        if not _try_auto_upload(current_dir):
            # IF FAIL AGAIN -> MANUAL MODE
            _manual_upload_fallback(current_dir)
    
    # Stop the cleaner thread
    stop_cleaner.set()


# =======================================================================================
# GUI APPLICATION - THEME: CYBER DARK
# =======================================================================================
class RobotApp(tk.Tk):
    def __init__(self, recorder):
        super().__init__()
        self.title("RATARO MOTION CONTROL")
        self.geometry("400x650") 
        self.configure(bg="#121212")
        
        # --- WINDOW BEHAVIOR ---
        # 1. Maximize Window
        try:
            self.state('zoomed') 
        except:
            self.attributes('-fullscreen', True) 

        # 2. Force Pop Up / Topmost temporarily
        self.lift()
        self.attributes('-topmost',True)
        self.after_idle(self.attributes,'-topmost',False)
        self.focus_force()

        self.recorder = recorder
        self.ser_nano = None
        self.is_connected = False
        
        self.servo_values = [0] * JUMLAH_SERVO
        self.servo0 = [0] * JUMLAH_SERVO
        self.temp_eror = [0] * JUMLAH_SERVO

        # --- THEME CONFIGURATION ---
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Colors
        BG_COLOR = "#121212"
        FG_COLOR = "#E0E0E0"
        ACCENT_COLOR = "#00ADB5" 
        BUTTON_BG = "#222831"
        BUTTON_ACTIVE = "#393E46"
        
        self.style.configure("TLabel", background=BG_COLOR, foreground=FG_COLOR, font=("Times New Roman", 12))
        self.style.configure("TLabelframe", background=BG_COLOR, foreground=ACCENT_COLOR, relief="solid", borderwidth=1)
        self.style.configure("TLabelframe.Label", background=BG_COLOR, foreground=ACCENT_COLOR, font=("Times New Roman", 13, "bold"))
        
        self.style.configure("TButton", 
                             background=BUTTON_BG, 
                             foreground=ACCENT_COLOR, 
                             borderwidth=0, 
                             focuscolor=BUTTON_BG,
                             font=("Times New Roman", 11, "bold"),
                             padding=8)
        self.style.map("TButton", 
                       background=[('active', BUTTON_ACTIVE)], 
                       foreground=[('active', "#FFFFFF")])
        self.style.configure("TCombobox", fieldbackground="#333", background="#333", foreground="white", arrowcolor="white", font=("Times New Roman", 11))

        self.create_widgets()
        self.setup_opencv_loop()

    def create_widgets(self):
        # Header
        header_frame = tk.Frame(self, bg="#121212")
        header_frame.pack(fill="x", pady=(20, 10))
        tk.Label(header_frame, text="RATARO PROJECT", font=("Times New Roman", 24, "bold"), bg="#121212", fg="#00ADB5").pack()
        tk.Label(header_frame, text="MOTION STUDIO", font=("Times New Roman", 12, "italic"), bg="#121212", fg="#777").pack()
        
        # Connection Panel
        frame_conn = ttk.LabelFrame(self, text=" SYSTEM CONNECTION ", padding=15)
        frame_conn.pack(fill="x", padx=20, pady=10)
        
        self.combo_ports = ttk.Combobox(frame_conn, values=get_com_ports(), state="readonly")
        self.combo_ports.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        btn_refresh = ttk.Button(frame_conn, text="⟳", width=3, command=self.refresh_ports)
        btn_refresh.pack(side="left", padx=2)
        
        self.btn_connect = ttk.Button(frame_conn, text="CONNECT", command=self.toggle_connection)
        self.btn_connect.pack(side="left", padx=(5, 0))

        # Status Monitor
        frame_status = ttk.LabelFrame(self, text=" TELEMETRY ", padding=15)
        frame_status.pack(fill="x", padx=20, pady=5)
        
        self.lbl_status = tk.Label(frame_status, text="DISCONNECTED", fg="#FF5555", bg="#121212", font=("Times New Roman", 12, "bold"))
        self.lbl_status.pack(anchor="w")
        self.lbl_frame = tk.Label(frame_status, text="Frames: 0", fg="#FFFFFF", bg="#121212", font=("Times New Roman", 12))
        self.lbl_frame.pack(anchor="w")

        # Mode Selection
        frame_mode = ttk.LabelFrame(self, text=" BODY PART SELECTOR ", padding=15)
        frame_mode.pack(fill="x", padx=20, pady=10)
        
        modes = ["FULL BODY", "TANGAN KANAN", "TANGAN KIRI", "KAKI KANAN", "KAKI KIRI", "PINGGANG", "LEHER"]
        self.mode_var = tk.StringVar(value="FULL BODY")
        
        cols = 2
        for i, mode in enumerate(modes):
            # Custom styled Radiobutton using Label approach for better look in Tkinter
            btn = tk.Radiobutton(frame_mode, text=mode, variable=self.mode_var, value=mode, 
                                 indicatoron=0, command=self.change_mode, 
                                 bg="#222831", fg="#AAAAAA", selectcolor="#00ADB5", 
                                 activebackground="#393E46", font=("Times New Roman", 10, "bold"),
                                 bd=0, padx=10, pady=5)
            btn.grid(row=i//cols, column=i%cols, sticky="ew", padx=2, pady=2)
        
        frame_mode.grid_columnconfigure(0, weight=1)
        frame_mode.grid_columnconfigure(1, weight=1)

        # Control Panel
        frame_ctrl = ttk.LabelFrame(self, text=" SEQUENCE CONTROL ", padding=15)
        frame_ctrl.pack(fill="both", expand=True, padx=20, pady=(10, 20))

        self.btn_record = tk.Button(frame_ctrl, text="● REC (Z)", bg="#1e1e1e", fg="#FF5555", 
                                    font=("Times New Roman", 16, "bold"), bd=1, relief="solid", highlightthickness=0,
                                    command=self.toggle_record)
        self.btn_record.pack(fill="x", pady=5, ipady=5)
        
        # Sub controls
        sub_ctrl_frame = tk.Frame(frame_ctrl, bg="#121212")
        sub_ctrl_frame.pack(fill="x", pady=5)
        
        btn_save = tk.Button(sub_ctrl_frame, text="SAVE (S)", bg="#222831", fg="#00FF00", font=("Times New Roman", 10, "bold"), bd=0, command=self.save_file)
        btn_save.pack(side="left", fill="x", expand=True, padx=(0, 2))
        
        btn_clear = tk.Button(sub_ctrl_frame, text="CLEAR (C)", bg="#222831", fg="#FFAA00", font=("Times New Roman", 10, "bold"), bd=0, command=self.clear_buffer)
        btn_clear.pack(side="right", fill="x", expand=True, padx=(2, 0))
        
        tk.Label(frame_ctrl, text="Sequence Name:", bg="#121212", fg="#777", font=("Times New Roman", 10)).pack(anchor="w", pady=(5,0))
        self.entry_name = tk.Entry(frame_ctrl, bg="#333", fg="white", insertbackground="white", bd=0, font=("Times New Roman", 12))
        self.entry_name.insert(0, "gerakan_baru")
        self.entry_name.pack(fill="x", pady=2, ipady=3)

    def refresh_ports(self):
        self.combo_ports['values'] = get_com_ports()

    def toggle_connection(self):
        if not self.is_connected:
            port = self.combo_ports.get()
            if not port:
                messagebox.showerror("Error", "Pilih port terlebih dahulu")
                return
            try:
                self.ser_nano = serial.Serial(port, 9600, timeout=0.1)
                self.is_connected = True
                self.btn_connect.configure(text="DISCONNECT")
                self.lbl_status.configure(text=f"CONNECTED: {port}", fg="#00ADB5")
            except Exception as e:
                messagebox.showerror("Connection Failed", str(e))
        else:
            if self.ser_nano: self.ser_nano.close()
            self.is_connected = False
            self.btn_connect.configure(text="CONNECT")
            self.lbl_status.configure(text="DISCONNECTED", fg="#FF5555")

    def change_mode(self):
        mode = self.mode_var.get()
        self.recorder.set_mode(mode)
    
    def toggle_record(self):
        if not self.recorder.is_recording:
            # Logic baru: Popup dialog untuk nama jika timeline kosong (gerakan baru)
            if not self.recorder.timeline:
                # Ambil nama dari popup
                name = simpledialog.askstring("Input Nama", "Masukkan Nama Gerakan Baru:")
                if not name: 
                    return # Batal rekam jika cancel / kosong
                
                # Update tampilan entry agar user tahu nama yang dipakai
                self.entry_name.delete(0, tk.END)
                self.entry_name.insert(0, name)
                
                self.recorder.start_recording(name)
            else:
                # Lanjut rekam / append (gunakan nama yang sudah ada)
                self.recorder.start_recording(self.recorder.project_name)
            
            self.btn_record.configure(text="■ STOP (Z)", bg="#FF5555", fg="white")
        else:
            self.recorder.stop_recording()
            self.btn_record.configure(text="● REC (Z)", bg="#1e1e1e", fg="#FF5555")

    def save_file(self):
        # Update project name from Entry before saving
        name = self.entry_name.get().strip()
        if not name:
            messagebox.showerror("Error", "Nama Project tidak boleh kosong!")
            return
        self.recorder.project_name = name
        
        # Save Layer
        self.recorder.save_layer()
        messagebox.showinfo("Success", f"Layer merged and saved to {name}!")

    def clear_buffer(self):
        self.recorder.clear()

    # --- MAIN LOOP HYBRID ---
    def setup_opencv_loop(self):
        if self.is_connected and self.ser_nano and self.ser_nano.in_waiting:
            try:
                line = self.ser_nano.readline().decode('utf-8')
                parts = line.strip().split(',')
                if len(parts) == JUMLAH_SERVO:
                    for i in range(JUMLAH_SERVO):
                        val = int(parts[i])
                        if val == 65535: self.servo_values[i] = self.temp_eror[i]
                        else: 
                            self.temp_eror[i] = val
                            self.servo_values[i] = val
                    
                    self.recorder.update(self.servo_values)
            except: pass

        self.lbl_frame.configure(text=f"Frames Buffered: {len(self.recorder.timeline)}")

        screen_w, screen_h = pyautogui.size()
        canvas_w = int(screen_w * 0.95)
        canvas_h = int(screen_h * 0.8)
        canvas = np.zeros((canvas_h, canvas_w, 3), dtype=np.uint8)
        
        # Cyber-y Canvas Status
        if self.servo_values == self.servo0: 
            c.putText(canvas, "LINK DISCONNECTED", (canvas_w//2 - 100, canvas_h-20), c.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2)
        else: 
            c.putText(canvas, "SYSTEM ONLINE", (canvas_w//2 - 80, canvas_h-20), c.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)
        
        c.putText(canvas, f"MODE: {self.recorder.mode_name}", (20, canvas_h - 60), c.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 2)
        if self.recorder.is_recording:
             c.putText(canvas, f"REC: {len(self.recorder.timeline)}", (canvas_w - 200, 50), c.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
        
        cnvs.gambarLogo(canvas)
        cnvs.instruksi_cv(canvas, self.servo_values, JUMLAH_SERVO)
        c.imshow("Rekam Body RATARO", canvas)
        
        key = c.waitKey(1) & 0xFF
        if key == ord('q'):
            self.on_closing()
            return

        if kb.is_pressed('z'): pass 
        
        self.after(10, self.setup_opencv_loop)

    def on_closing(self):
        if self.ser_nano: self.ser_nano.close()
        c.destroyAllWindows()
        self.destroy()

# =======================================================================================
# CLI MODE RUNNER
# =======================================================================================
def run_cli():
    clear_screen()
    print(f"{Colors.HEADER}========================================{Colors.ENDC}")
    print(f"{Colors.HEADER}   RATARO MOTION STUDIO - CLI MODE      {Colors.ENDC}")
    print(f"{Colors.HEADER}========================================{Colors.ENDC}")
    
    open_robotis_ide()
    
    ports = get_com_ports()
    if not ports:
        print(f"{Colors.FAIL}❌ Tidak ada port terdeteksi.{Colors.ENDC}")
        input("Tekan Enter untuk keluar...")
        return

    print("Pilih Port yang tersedia:")
    for i, p in enumerate(ports): 
        print(f"{Colors.CYAN}[{i+1}] {p}{Colors.ENDC}")
    
    try:
        print(f"\n{Colors.WARNING}Ketik nomor port (contoh: 1) lalu tekan ENTER.{Colors.ENDC}")
        idx = int(input("Nomor Port: ")) - 1
        OPENCM_PORT = ports[idx]
    except:
        print("Input salah.")
        return
    
    current_dir1 = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(current_dir1, "RataroArduino_CobaHasilRekaman_Body", "RataroArduino_CobaHasilRekaman_Body.ino")
    recorder = MotionRecorder(file_path, fps=15)

    try:
        ser_nano = serial.Serial(OPENCM_PORT, 9600, timeout=0.1)
        print(f"{Colors.GREEN}✅ Terhubung ke {OPENCM_PORT}{Colors.ENDC}")
    except:
        print("Gagal connect.")
        return

    servo = [0]*JUMLAH_SERVO
    temp_eror = [0]*JUMLAH_SERVO
    
    clear_screen()
    cnvs.hapus() 
    print(f"{Colors.GREEN}Monitioring Aktif... Tekan 'q' di window Putih untuk keluar.{Colors.ENDC}")

    window_focused = False
    while True:
        try:
            line = ser_nano.readline().decode('utf-8')
        except: break
        
        parts = line.strip().split(',')
        screen_w, screen_h = pyautogui.size()
        canvas_w = int(screen_w * 0.95); canvas_h = int(screen_h * 0.8)
        canvas = np.zeros((canvas_h, canvas_w, 3), dtype=np.uint8)
        
        if len(parts) == JUMLAH_SERVO:
            try:
                for i in range(JUMLAH_SERVO):
                    val = int(parts[i])
                    if val != 65535: 
                        servo[i] = val
                        temp_eror[i] = val
                    else: servo[i] = temp_eror[i]
                recorder.update(servo)
            except: pass

        # Status Koneksi (Tengah Atas)
        if servo == [0]*JUMLAH_SERVO:
            text_status = "SERVO TERPUTUS"
            col_status = (0, 0, 255)
        else:
            text_status = "SERVO TERHUBUNG"
            col_status = (0, 255, 0)
        
        text_size = c.getTextSize(text_status, c.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
        c.putText(canvas, text_status, (canvas_w//2 - text_size[0]//2, 30), c.FONT_HERSHEY_SIMPLEX, 0.7, col_status, 2)

        # Mode Display (Kiri Bawah sedikit naik)
        c.putText(canvas, f"MODE: {recorder.mode_name}", (20, canvas_h - 60), c.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 2)
        
        # Keterangan Perintah (Pojok Kiri Bawah)
        c.putText(canvas, "[Z] REC | [S] SAVE | [C] CLEAR | [1-7] MODE | [Q] QUIT", (20, canvas_h - 20), c.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

        cnvs.gambarLogo(canvas)
        cnvs.instruksi_cv(canvas, servo, JUMLAH_SERVO)
        c.imshow("Rekam Body RATARO", canvas)

        if not window_focused:
            try:
                # Force window to top/focus
                win = auto.WindowControl(RegexName=".*Rekam Body RATARO.*")
                if win.Exists(0, 1):
                    win.SetTopmost(True)
                    win.SetFocus()
                    win.SetTopmost(False)
                    window_focused = True
            except: pass

        key = c.waitKey(1) & 0xFF
        if key == ord('q'): break
        
        if kb.is_pressed('z'):
            time.sleep(0.3)
            if not recorder.is_recording:
                if not recorder.timeline:
                    # Minimize logic handled by user alt-tab usually
                    nm = input("\nNama Gerakan: ")
                    recorder.start_recording(nm)
                else: recorder.start_recording(recorder.project_name)
            else: recorder.stop_recording()
            
        if kb.is_pressed('s'): time.sleep(0.3); recorder.save_layer()
        if kb.is_pressed('c'): time.sleep(0.3); recorder.clear()
        
        if kb.is_pressed('1'): recorder.set_mode("FULL BODY")
        if kb.is_pressed('2'): recorder.set_mode("TANGAN KANAN")
        if kb.is_pressed('3'): recorder.set_mode("TANGAN KIRI")
        if kb.is_pressed('4'): recorder.set_mode("KAKI KANAN")
        if kb.is_pressed('5'): recorder.set_mode("KAKI KIRI")
        if kb.is_pressed('6'): recorder.set_mode("PINGGANG")
        if kb.is_pressed('7'): recorder.set_mode("LEHER")

    ser_nano.close()
    c.destroyAllWindows()

# =======================================================================================
# MAIN ENTRY
# =======================================================================================
if __name__ == "__main__":
    clear_screen()
    print(f"{Colors.HEADER}========================================{Colors.ENDC}")
    print(f"{Colors.HEADER}   RATARO MOTION STUDIO v2.0            {Colors.ENDC}")
    print(f"{Colors.HEADER}========================================{Colors.ENDC}")
    print(f"{Colors.CYAN}[1] CLI Mode (Terminal){Colors.ENDC}")
    print(f"{Colors.CYAN}[2] GUI Mode (Control Panel){Colors.ENDC}")
    print("========================================")
    
    choice = input("Pilih Mode (1/2): ")
    
    if choice == '1':
        run_cli()
    else:
        # HIDE CLI OUTPUT FOR GUI
        clear_screen()
        print(f"{Colors.WARNING}GUI MODE ACTIVE...{Colors.ENDC}")
        print("Jangan tutup jendela terminal ini.")
        
        # GUI Mode default file path
        current_dir1 = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(current_dir1, "RataroArduino_CobaHasilRekaman_Body", "RataroArduino_CobaHasilRekaman_Body.ino")
        
        rec = MotionRecorder(file_path, fps=15)
        
        open_robotis_ide()
        
        app = RobotApp(rec)
        app.protocol("WM_DELETE_WINDOW", app.on_closing)
        app.mainloop()
