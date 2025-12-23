import os
import shutil
import zipfile
import sys

def reset_folder():
    # Mendapatkan direktori tempat script ini berada
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Nama file yang harus dipertahankan
    zip_filename = "ROBOTIS-v1.0.4-windows.zip"
    script_filename = os.path.basename(__file__)
    
    zip_path = os.path.join(current_dir, zip_filename)
    
    # Cek keberadaan file zip
    if not os.path.exists(zip_path):
        print(f"[ERROR] File {zip_filename} tidak ditemukan di {current_dir}")
        input("Tekan Enter untuk keluar...")
        sys.exit(1)

    print(f"Memulai proses reset di: {current_dir}")
    print("Menghapus file dan folder (kecuali zip master)...")

    # Loop semua item di direktori
    for item in os.listdir(current_dir):
        item_path = os.path.join(current_dir, item)
        
        # Skip file zip dan script ini sendiri
        if item.lower() == zip_filename.lower() or item.lower() == script_filename.lower():
            continue
            
        try:
            if os.path.isfile(item_path) or os.path.islink(item_path):
                os.unlink(item_path) # Hapus file
                print(f"Deleted file: {item}")
            elif os.path.isdir(item_path):
                shutil.rmtree(item_path) # Hapus folder
                print(f"Deleted folder: {item}")
        except Exception as e:
            print(f"Gagal menghapus {item}: {e}")

    print("\nMengekstrak file zip...")
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(current_dir)
        print("Ekstraksi berhasil.")
    except Exception as e:
        print(f"[ERROR] Gagal mengekstrak zip: {e}")
        input("Tekan Enter untuk keluar...")
        sys.exit(1)

    print("Proses selesai. Menutup jendela...")
    sys.exit(0)

if __name__ == "__main__":
    reset_folder()
