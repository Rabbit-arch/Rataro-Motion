import os
import cv2 as c
import time
import pytesseract
import pyautogui
import pygetwindow as gw

def setup_tesseract():
    # Jika path sudah diset di environment variable, gunakan itu
    if os.environ.get('TESSERACT_CMD'):
        pytesseract.pytesseract.tesseract_cmd = os.environ.get('TESSERACT_CMD')
        return

    # Daftar path umum Tesseract di Windows
    common_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.join(os.getenv('LOCALAPPDATA', ''), r"Tesseract-OCR\tesseract.exe") 
    ]
    
    found = False
    for path in common_paths:
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            print(f"✅ Tesseract ditemukan di: {path}")
            found = True
            break
            
    if not found and os.name == 'nt':
        print("⚠️ Tesseract tidak ditemukan di lokasi standar. Pastikan sudah terinstall dan masuk ke PATH.")

# Panggil fungsi setup saat modul diimport
setup_tesseract()


def hapus():
    if os.name == 'nt':
        os.system("cls")
    else:
        os.system("clear")
    print("Program untuk membaca derajat servo dari OpenCM")
    print("Pastikan OpenCM sudah di-upload dengan kode yang sesuai (11 servo)")
    print("Tekan 'z' untuk menampilkan/menghentikan derajat servo di terminal")
    print("Tekan 'delete' untuk membersihkan layar")
    print("Tekan 'q' pada jendela OpenCV untuk keluar")
    print("Tekan 'x' untuk menghentikan perekaman")


def instruksi_cv(canvas, servo_data, JUMLAH_SERVO):
    canvas_h, canvas_w, _ = canvas.shape
    # --- RESPONSIVE LOGIC ---
    BASE_W, BASE_H = 1600, 600
    scale_w = canvas_w / BASE_W
    scale_h = canvas_h / BASE_H
    scale = min(scale_w, scale_h) # Gunakan scale terkecil agar rasio tetap
    
    col_header = (0, 255, 255)
    font = c.FONT_HERSHEY_SIMPLEX
    
    # Header Status
    c.putText(canvas, f"MONITORING RATARO ({JUMLAH_SERVO} SERVO)", (int(20*scale), int(30*scale)), font, 0.7*scale, (0, 255, 0), 2)
    c.putText(canvas, "[Z] Rekam  |  [X] Stop  |  [DEL] Clear  |  [Q] Quit", (int(20*scale), int(60*scale)), font, 0.6*scale, col_header, 1)
    
    list_id = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 1, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32]
    
    font_scale_val = 0.5 * scale
    col = (255, 255, 255)
    col_val = (0, 255, 255) 
    
    posisi_x = int(30 * scale)
    y_id = int(100 * scale)
    y_val = int(120 * scale)
    start_x = int(90 * scale) + posisi_x
    gap = int(50 * scale)

    # Label Awal
    c.putText(canvas, "ID      : ", (posisi_x, y_id), font, font_scale_val, col, 1)
    c.putText(canvas, "Derajat : ", (posisi_x, y_val), font, font_scale_val, col, 1)

    if len(servo_data) == len(list_id):
        for i in range(len(list_id)):
            pos_x = start_x + (i * gap)
            c.putText(canvas, str(list_id[i]), (pos_x, y_id), font, font_scale_val, col, 1)
            c.putText(canvas, str(servo_data[i]), (pos_x, y_val), font, font_scale_val, col_val, 1)

        data_servo_kanan = [servo_data[15], servo_data[17], servo_data[19], servo_data[21], servo_data[23], servo_data[25]]
        data_servo_kiri = [servo_data[14], servo_data[16], servo_data[18], servo_data[20], servo_data[22], servo_data[24]]
        data_servo_leher = [servo_data[26], servo_data[27], servo_data[28]]
        data_servo_pinggang = [servo_data[12], servo_data[13]]
        data_servo_kaki_kanan = [servo_data[0], servo_data[2], servo_data[4], servo_data[6], servo_data[8], servo_data[10]]
        data_servo_kaki_kiri = [servo_data[1], servo_data[3], servo_data[5], servo_data[7], servo_data[9], servo_data[11]]
        
        jarak = int(360 * scale)
        jarak_y = int(50 * scale)
        
        # Helper function untuk format string rata
        def fmt_list(lst): return " ".join([f"{s: <4}" for s in lst])

        groups = [
            (f"Tangan Kanan :  19   21   23    25   27   29", "Derajat Kanan :  " + fmt_list(data_servo_kanan), canvas_w - jarak, 160),
            (f"Tangan Kiri  :  18   20   22    24   26   28", "Derajat Kiri  :  " + fmt_list(data_servo_kiri), jarak, 160),
            (f"Pinggang         :   1    17", "Derajat Pinggang :  " + fmt_list(data_servo_pinggang), canvas_w//2, 240),
            (f"Leher & Kepala   :  30    31    32", "Derajat Leher    :  " + fmt_list(data_servo_leher), canvas_w//2, 300),
            (f"Kaki Kanan    :  5    7    9    11   13   15", "Derajat Kanan :  " + fmt_list(data_servo_kaki_kanan), canvas_w - jarak, 360 + 20),
            (f"Kaki Kiri     :  6    8   10   12   14   16", "Derajat Kiri  :  " + fmt_list(data_servo_kaki_kiri), jarak, 360 + 20)
        ]

        for title, val_str, ref_x, base_y_orig in groups:
            # Hitung posisi Y relatif
            base_y = int(base_y_orig * scale) + jarak_y
            
            # Hitung lebar teks untuk centering atau alignment
            (w_title, h), _ = c.getTextSize(title, font, font_scale_val, 1)
            (w_val, h), _ = c.getTextSize(val_str, font, font_scale_val, 1)
            
            # Logika alignment sederhana berdasarkan ref_x
            # Jika di tengah (sekitar canvas_w // 2)
            if abs(ref_x - canvas_w//2) < 50:
                x_pos = ref_x - w_title // 2
                x_val_pos = ref_x - w_val // 2
            # Jika di kanan (lebih besar dari setengah)
            elif ref_x > canvas_w // 2:
                x_pos = ref_x - w_title
                x_val_pos = ref_x - w_val
            # Jika di kiri
            else:
                x_pos = ref_x
                x_val_pos = ref_x

            c.putText(canvas, title, (x_pos, base_y), font, font_scale_val, col, 1)
            c.putText(canvas, val_str, (x_val_pos, base_y + int(20 * scale)), font, font_scale_val, col_val, 1)

    else:
        c.putText(canvas, "Menunggu data...", (canvas_w//2 - 100, canvas_h//2), font, 1*scale, (0,0,255), 2)
    


def gambarLogo(canvas):
    canvas_h, canvas_w, _ = canvas.shape
    current_dir1 = os.path.dirname(os.path.abspath(__file__))
    BASE_W, BASE_H = 1600, 600
    scale_w = canvas_w / BASE_W
    scale_h = canvas_h / BASE_H
    scale = min(scale_w, scale_h)

    image_path = os.path.join(current_dir1, "LOGO", "IRIS3.png")
    image_path2 = os.path.join(current_dir1, "LOGO", "RATARO.png")
    image_path3 = os.path.join(current_dir1, "LOGO", "Logo Robotech.png")
    # ==================================================================================================
    img3 = c.imread(image_path3)
    img2 = c.imread(image_path2)
    img = c.imread(image_path)
    if img is not None:
        ukuran_resize = int(260 * scale)
        lokasi_y = int(150 * scale)
        lokasi_x = canvas_w - ukuran_resize - int(40 * scale)
        img_resized = c.resize(img, (ukuran_resize, ukuran_resize))
        try: canvas[lokasi_y:lokasi_y+ukuran_resize, lokasi_x:lokasi_x+ukuran_resize] = img_resized
        except: pass
    
    if img2 is not None:
        ukuran_resize = int(270 * scale)
        lokasi_y = int(140 * scale)
        lokasi_x = int(40 * scale)
        img_resized2 = c.resize(img2, (ukuran_resize, ukuran_resize))
        try: canvas[lokasi_y:lokasi_y+ukuran_resize, lokasi_x:lokasi_x+ukuran_resize] = img_resized2
        except: pass
    
    if img3 is not None:
        ukuran_resize = int((BASE_H - 80) * scale) # Scale relative to height
        lokasi_y = canvas_h // 2 - ukuran_resize // 2
        lokasi_x = canvas_w // 2 - ukuran_resize // 2
        img_resized3 = c.resize(img3, (ukuran_resize, ukuran_resize))

        alpha = 0.3 
        beta = 0.07
        gamma = 0
        try:
            roi = canvas[lokasi_y:lokasi_y+ukuran_resize, lokasi_x:lokasi_x+ukuran_resize]
            blended = c.addWeighted(roi, alpha, img_resized3, beta, gamma)
            canvas[lokasi_y:lokasi_y+ukuran_resize, lokasi_x:lokasi_x+ukuran_resize] = blended
        except: pass
    # ==================================================================================================
    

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
        elif "Port is missing" in text:
            return 11
        else:
            return False
    except Exception as e:
        print(f"❌ Terjadi kesalahan saat OCR: {e}")
        return False