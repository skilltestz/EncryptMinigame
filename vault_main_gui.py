import json, hashlib, os, base64, random, string, inspect
import tkinter as tk
from tkinter import messagebox, simpledialog
import game_library

VAULT_FILE = 'system_core.dat' 
ATTEMPT_FILE = '.sys_log_cache'
SHUFFLE_SEED = 999 
INTERNAL_MASTER_KEY = "SECRET_OBFUSCATION_KEY"

# --- [ Security Tools ] ---
def crypt_data(data, key):
    key_bytes = hashlib.sha256(key.encode()).digest()
    data_bytes = data.encode() if isinstance(data, str) else data
    res = bytearray()
    for i, b in enumerate(data_bytes):
        res.append(b ^ key_bytes[i % len(key_bytes)])
    return res

def get_shuffle_map(reverse=False):
    idx = list(range(8)); rng = random.Random(SHUFFLE_SEED)
    shuffled = idx[:]; rng.shuffle(shuffled)
    if reverse:
        rev = [0]*8
        for o, s in enumerate(shuffled): rev[s] = o
        return rev
    return shuffled

def shuffle_obfuscate(s, decrypt=False):
    if not s or len(s) != 8: return s
    mapping = get_shuffle_map(reverse=decrypt)
    res = [""] * 8
    for i, char in enumerate(s): res[mapping[i]] = char
    return "".join(res)

def get_func_integrity(func):
    return hashlib.sha256(inspect.getsource(func).encode()).hexdigest()

def save_vault(data, password):
    json_str = json.dumps(data)
    encrypted_bytes = crypt_data(json_str, password)
    with open(VAULT_FILE, 'wb') as f:
        f.write(encrypted_bytes)

def load_vault(password):
    if not os.path.exists(VAULT_FILE): return None
    with open(VAULT_FILE, 'rb') as f:
        encrypted_bytes = f.read()
    try:
        decrypted_bytes = crypt_data(encrypted_bytes, password)
        return json.loads(decrypted_bytes.decode())
    except:
        return None

def update_attempts_count(current_fail):
    with open(ATTEMPT_FILE, 'w') as f: f.write(str(current_fail))

def get_attempts_count():
    if not os.path.exists(ATTEMPT_FILE): return 0
    try:
        with open(ATTEMPT_FILE, 'r') as f: return int(f.read().strip())
    except: return 0

# --- [ GUI Application ] ---
class VaultApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Master Vault System")
        self.root.geometry("500x400")
        self.current_password = None
        self.config = None

        # เช็คการล็อกระบบ
        self.fails = get_attempts_count()
        if self.fails >= 5 and not os.path.exists(VAULT_FILE):
            messagebox.showerror("System Locked", "ระบบถูกล็อกถาวรแล้ว!")
            self.root.destroy()
            return

        if not os.path.exists(VAULT_FILE):
            self.show_setup_screen()
        else:
            self.show_login_screen()

    def clear_screen(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    # --- หน้าจอ 1: Setup ---
    def show_setup_screen(self):
        self.clear_screen()
        tk.Label(self.root, text="INITIAL SETUP", font=("Arial", 20, "bold")).pack(pady=20)
        
        tk.Label(self.root, text="ตั้งรหัส Master Password:").pack()
        pass_entry = tk.Entry(self.root, show="*")
        pass_entry.pack(pady=5)

        tk.Label(self.root, text="ความลับที่ต้องการซ่อน:").pack()
        secret_entry = tk.Entry(self.root)
        secret_entry.pack(pady=5)

        def btn_setup():
            pwd = pass_entry.get()
            secret = secret_entry.get()
            if not pwd or not secret:
                messagebox.showwarning("Warning", "กรุณากรอกข้อมูลให้ครบ")
                return
            
            all_games = [f for n, f in inspect.getmembers(game_library, inspect.isfunction) if n.startswith('game_')]
            stage_setup, keys, hashes = [], [], []
            for func in all_games:
                k = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
                keys.append(k)
                hashes.append(hashlib.sha256(k.encode()).hexdigest())
                stage_setup.append({"name": func.__name__, "integrity": get_func_integrity(func)})

            hidden = [base64.b64encode(crypt_data(k, INTERNAL_MASTER_KEY)).decode() for k in keys]
            master_key = "".join(keys)
            enc_treasure = base64.b64encode(crypt_data(secret, master_key)).decode()
            
            data = {
                "max_attempts": 5,
                "stage_setup": stage_setup,
                "verification_hashes": hashes,
                "hidden_answers": hidden,
                "encrypted_vault": enc_treasure,
                "master_verification": hashlib.sha256(master_key.encode()).hexdigest(),
                "progress": [""] * len(all_games)
            }
            save_vault(data, pwd)
            update_attempts_count(0)
            messagebox.showinfo("Success", "สร้างตู้เซฟสำเร็จ!")
            self.show_login_screen()

        tk.Button(self.root, text="Create Vault", command=btn_setup, bg="lightblue").pack(pady=20)

    # --- หน้าจอ 2: Login ---
    def show_login_screen(self):
        self.clear_screen()
        self.fails = get_attempts_count()
        
        tk.Label(self.root, text="VAULT LOGIN", font=("Arial", 20, "bold")).pack(pady=30)
        tk.Label(self.root, text=f"คุณมีโอกาสเหลืออีกครั้งตามที่ตั้งไว้").pack()
        
        pass_entry = tk.Entry(self.root, show="*")
        pass_entry.pack(pady=10)

        def btn_login():
            pwd = pass_entry.get()
            config = load_vault(pwd)

            if config is None:
                self.fails += 1
                update_attempts_count(self.fails)
                messagebox.showerror("Error", f"รหัสผิด! (สะสมความผิด: {self.fails})")
                
                # เราต้องโหลด config แบบไม่สนรหัสเพื่อมาอ่าน max_attempts (ในที่นี้ขอลัดใช้ try)
                if self.fails >= 5: # เช็ค default ป้องกันไว้ก่อน
                    if os.path.exists(VAULT_FILE): os.remove(VAULT_FILE)
                    messagebox.showerror("Locked", "ระบบถูกล็อกถาวรแล้ว!")
                    self.root.destroy()
                return

            max_allowed = config.get("max_attempts", 5)
            if self.fails >= max_allowed:
                if os.path.exists(VAULT_FILE): os.remove(VAULT_FILE)
                if os.path.exists(ATTEMPT_FILE): os.remove(ATTEMPT_FILE)
                messagebox.showerror("Destroyed", "คุณทำผิดเกินกำหนด ระบบทำลายตัวเอง!")
                self.root.destroy()
                return

            update_attempts_count(0)
            self.current_password = pwd
            self.config = config
            self.show_main_menu()

        tk.Button(self.root, text="Unlock", command=btn_login, bg="lightgreen").pack(pady=10)

    # --- หน้าจอ 3: Main Menu ---
    def show_main_menu(self):
        self.clear_screen()
        cleared = len([p for p in self.config['progress'] if p != ""])
        total = len(self.config['progress'])
        
        tk.Label(self.root, text="🏰 VAULT MENU", font=("Arial", 20, "bold")).pack(pady=10)
        tk.Label(self.root, text=f"Progress: {cleared} / {total}").pack(pady=5)

        frame = tk.Frame(self.root)
        frame.pack(pady=10)

        tk.Button(frame, text="[1] เล่นด่าน", width=25, command=self.menu_play).pack(pady=2)
        tk.Button(frame, text="[2] ดู Inventory", width=25, command=self.menu_inventory).pack(pady=2)
        tk.Button(frame, text="[3] เปิดตู้เซฟลับ", width=25, command=self.menu_open_vault).pack(pady=2)
        tk.Button(frame, text="[4] เปลี่ยนรหัสผ่าน", width=25, command=self.menu_change_pass).pack(pady=2)
        tk.Button(frame, text="[5] ตั้งค่าจำนวนครั้งที่กรอกผิด", width=25, command=self.menu_set_attempts).pack(pady=2)
        tk.Button(frame, text="[0] ล็อกเอาท์", width=25, command=self.show_login_screen).pack(pady=10)

    # --- ฟังก์ชันเมนูต่างๆ ---
    def menu_play(self):
        total = len(self.config['progress'])
        num = simpledialog.askinteger("Play", f"เลือกด่านที่ต้องการเล่น (1-{total}):", minvalue=1, maxvalue=total)
        if not num: return
        
        idx = num - 1
        if self.config['progress'][idx] != "":
            messagebox.showinfo("Info", "ด่านนี้ผ่านไปแล้ว!")
            return

        func_name = self.config['stage_setup'][idx]['name']
        func = getattr(game_library, func_name)
        
        if get_func_integrity(func) != self.config['stage_setup'][idx]['integrity']:
            messagebox.showerror("Cheat Detected", "🚫 ตรวจพบการดัดแปลงไฟล์ด่าน!")
            return

        # เปิดหน้าเล่นเกม
        self.clear_screen()
        game_frame = tk.Frame(self.root)
        game_frame.pack(expand=True, fill='both')
        
        # ฟังก์ชันที่จะถูกเรียกเมื่อด่านเล่นจบ
        def game_callback(is_win):
            if is_win:
                locked_key = self.config['hidden_answers'][idx]
                real_key = crypt_data(base64.b64decode(locked_key), INTERNAL_MASTER_KEY).decode()
                self.config['progress'][idx] = shuffle_obfuscate(real_key)
                save_vault(self.config, self.current_password)
                messagebox.showinfo("Win!", "✅ บันทึกรหัสเข้าคลังแล้ว!")
            else:
                messagebox.showerror("Lose", "💀 น่าเสียดาย! ลองใหม่นะ")
            self.show_main_menu() # กลับหน้าหลัก

        # ส่ง Frame และ Callback ไปให้ด่านจัดการ
        func(game_frame, game_callback)

    def menu_inventory(self):
        inv = "\n".join([f"ด่าน {i+1}: {shuffle_obfuscate(p, True) if p else '[ ยังไม่ได้รับ ]'}" 
                         for i, p in enumerate(self.config['progress'])])
        messagebox.showinfo("Inventory", inv)

    def menu_open_vault(self):
        keys = [shuffle_obfuscate(p, True) if p else "" for p in self.config['progress']]
        combined = "".join(keys)
        if hashlib.sha256(combined.encode()).hexdigest() == self.config['master_verification']:
            raw = base64.b64decode(self.config['encrypted_vault'])
            decrypted = crypt_data(raw, combined).decode()
            messagebox.showinfo("💎 SUCCESS!", f"ขุมทรัพย์คือ:\n\n{decrypted}")
        else:
            messagebox.showwarning("Failed", "❌ กุญแจยังไม่ครบหรือผิดพลาด!")

    def menu_change_pass(self):
        new_pass = simpledialog.askstring("Change Password", "ใส่ Master Password ใหม่:", show="*")
        if not new_pass: return
        confirm_pass = simpledialog.askstring("Change Password", "ยืนยัน Master Password ใหม่:", show="*")
        if new_pass == confirm_pass:
            self.current_password = new_pass
            save_vault(self.config, self.current_password)
            messagebox.showinfo("Success", "✅ เปลี่ยนรหัสผ่านและเข้ารหัสไฟล์ใหม่เรียบร้อย!")
        else: messagebox.showerror("Error", "รหัสผ่านไม่ตรงกัน!")

    def menu_set_attempts(self):
        curr = self.config.get("max_attempts", 5)
        new_max = simpledialog.askinteger("Settings", f"กำหนดจำนวนครั้งที่กรอกผิดได้\n(ปัจจุบัน: {curr})", minvalue=1)
        if new_max:
            self.config["max_attempts"] = new_max
            save_vault(self.config, self.current_password)
            messagebox.showinfo("Success", f"✅ ตั้งค่าโอกาสกรอกผิดเป็น {new_max} ครั้งเรียบร้อย!")

if __name__ == "__main__":
    root = tk.Tk()
    app = VaultApp(root)
    root.mainloop()