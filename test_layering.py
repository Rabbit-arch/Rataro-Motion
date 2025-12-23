import numpy as np
import json
import os
import shutil
from scipy.interpolate import CubicSpline

# Mocking the Colors class
class Colors:
    HEADER = ''
    BLUE = ''
    CYAN = ''
    GREEN = ''
    WARNING = ''
    FAIL = ''
    ENDC = ''

# Mocking GROUPS
GROUPS = {
    "FULL BODY": list(range(29)),
    "TANGAN KANAN": [15, 17, 19, 21, 23, 25],
    "TANGAN KIRI": [14, 16, 18, 20, 22, 24],
    "KAKI KANAN": [0, 2, 4, 6, 8, 10],
    "KAKI KIRI": [1, 3, 5, 7, 9, 11],
    "PINGGANG": [12, 13],
    "LEHER": [26, 27, 28]
}

# COPIED & ADAPTED Logic from MotionRecorder for isolated testing
class MotionRecorderTest:
    def __init__(self, base_path):
        self.base_path = os.path.dirname(os.path.abspath(base_path))
        self.ino_path = base_path
        self.mode_name = "FULL BODY"
        self.active_indices = GROUPS["FULL BODY"]
        self.project_name = "test_project"
        self.timeline = []
        self.timestamps = []

    def get_json_path(self):
        filename = f"{self.project_name}.json"
        return os.path.join(self.base_path, filename)

    def load_project_master(self):
        json_path = self.get_json_path()
        if os.path.exists(json_path):
            with open(json_path, 'r') as f:
                data = json.load(f)
            return np.array(data['frames']), np.array(data['durations'])
        return None, None

    def resize_array(self, data, target_length):
        current_len = len(data)
        if current_len == target_length: return data
        
        x_old = np.linspace(0, 1, current_len)
        x_new = np.linspace(0, 1, target_length)
        
        new_data = np.zeros((target_length, data.shape[1]), dtype=int)
        for i in range(data.shape[1]):
            new_data[:, i] = np.interp(x_new, x_old, data[:, i])
            
        return new_data

    def save_layer_logic(self):
        # 1. FORCED SMOOTHING (UPSAMPLING 5x)
        raw_data = np.array(self.timeline)
        raw_len = len(raw_data)
        target_len = raw_len * 5
        
        x_old = np.linspace(0, 1, raw_len)
        x_new = np.linspace(0, 1, target_len)
        
        layer_data = np.zeros((target_len, raw_data.shape[1]), dtype=int)
        for i in range(raw_data.shape[1]):
            try:
                cs = CubicSpline(x_old, raw_data[:, i], bc_type='clamped')
                layer_data[:, i] = np.round(cs(x_new)).astype(int)
            except:
                layer_data[:, i] = np.interp(x_new, x_old, raw_data[:, i])

        # Mock Duration
        if self.timestamps:
            total_dur = self.timestamps[-1]
            new_dt = int((total_dur / target_len) * 1000)
        else:
            new_dt = 40
            
        layer_durations = np.full(target_len, new_dt, dtype=int)
        
        # 2. SAFETY CLIPPING
        layer_data[:, 0:16] = np.clip(layer_data[:, 0:16], 0, 4095)
        layer_data[:, 16:29] = np.clip(layer_data[:, 16:29], 0, 1023)
        
        # 3. LOAD & MERGE
        master_frames, master_durations = self.load_project_master()
        
        if master_frames is None:
            final_frames = layer_data
            final_durations = layer_durations
            print(f"Creating New Master ({len(final_frames)} frames)")
        else:
            len_master = len(master_frames)
            len_layer = len(layer_data)
            max_len = max(len_master, len_layer)
            
            print(f"Merging: Master({len_master}) vs Layer({len_layer}) -> Max({max_len})")
            
            if len_master < max_len:
                master_frames = self.resize_array(master_frames, max_len)
                total_ms = np.sum(master_durations)
                new_dt_m = max(10, int(total_ms / max_len))
                master_durations = np.full(max_len, new_dt_m, dtype=int)
                
            if len_layer < max_len:
                layer_data = self.resize_array(layer_data, max_len)
                
            final_frames = master_frames.copy()
            final_durations = master_durations
            
            print(f"Injecting columns: {self.active_indices}")
            for idx in self.active_indices:
                final_frames[:, idx] = layer_data[:, idx]
                
        # 3. SAVE JSON
        json_content = {
            "project_name": self.project_name,
            "frames": final_frames.tolist(),
            "durations": final_durations.tolist()
        }
        with open(self.get_json_path(), 'w') as f:
            json.dump(json_content, f)

# TEST RUNNER
def run_test():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    test_ino = os.path.join(base_dir, "test.ino")
    
    # Clean up previous
    json_path = os.path.join(base_dir, "test_project.json")
    if os.path.exists(json_path): os.remove(json_path)
    
    rec = MotionRecorderTest(test_ino)
    
    # 1. Record KAKI (Legs) - 10 Frames
    rec.active_indices = GROUPS["KAKI KANAN"]
    rec.mode_name = "KAKI KANAN"
    # Create valid shape (10 frames, 29 servos)
    rec.timeline = np.zeros((10, 29), dtype=int).tolist()
    # Set Kaki Kanan values to 500
    for frame in rec.timeline:
        for idx in rec.active_indices:
            frame[idx] = 500
    
    print("\n--- Saving Layer 1 (KAKI KANAN: 10 frames recorded -> 50 Upsampled) ---")
    rec.save_layer_logic()
    
    # Verify JSON 1
    with open(json_path, 'r') as f:
        d = json.load(f)
        frames = np.array(d['frames'])
        print(f"JSON 1 Frames: {len(frames)}")
        assert len(frames) == 50 # 10 * 5 = 50
        assert frames[0][0] == 500 # Servo 0 is Kaki Kanan
        assert frames[0][14] == 0 # Servo 14 is Tangan (should be 0)

    # 2. Record TANGAN (Arms) - 20 Frames (Longer!)
    rec.active_indices = GROUPS["TANGAN KANAN"]
    rec.mode_name = "TANGAN KANAN"
    rec.timeline = np.zeros((20, 29), dtype=int).tolist()
    # Set Tangan values to 800
    for frame in rec.timeline:
        for idx in rec.active_indices:
            frame[idx] = 800
            
    print("\n--- Saving Layer 2 (TANGAN KANAN: 20 frames recorded -> 100 Upsampled) ---")
    rec.save_layer_logic()
    
    # Verify JSON 2
    # Layer 1 (50 frames) vs Layer 2 (100 frames) --> Max 100 frames
    with open(json_path, 'r') as f:
        d = json.load(f)
        frames = np.array(d['frames'])
        print(f"JSON 2 Frames: {len(frames)}")
        assert len(frames) == 100 # 20 * 5 = 100 > 50
        
        # Check Tangan (Direct map)
        assert frames[0][15] == 800
        
        # Check Kaki (Stretched 50 -> 100, value should still be approx 500)
        print(f"Debug Kaki val: {frames[0][0]}")
        assert 490 <= frames[0][0] <= 510 
        assert 490 <= frames[50][0] <= 510 # Middle check

    print("\n✅ TEST PASSED: Scaling & Merging worked.")

if __name__ == "__main__":
    run_test()
