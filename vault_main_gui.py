import json
import hashlib
import hmac
import os
import base64
import secrets
import inspect
import tkinter as tk
from tkinter import messagebox, simpledialog

try:
    from cryptography.fernet import Fernet, InvalidToken
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes as crypto_hashes
except ImportError:
    _r = tk.Tk()
    _r.withdraw()
    messagebox.showerror(
        "Missing Library",
        "กรุณาติดตั้ง cryptography ก่อนรัน:\n\n  pip install cryptography\n\nหรือใช้ start_vault.bat",
    )
    raise SystemExit(1)

import game_library

VAULT_FILE = "system_core.dat"
ATTEMPT_FILE = ".sys_log"


# --- [ Crypto Core ] ---

def get_source_fingerprint() -> str:
    """SHA256 รวมของ vault_main_gui.py + game_library.py
    เปลี่ยนไฟล์ใดก็ตาม → fingerprint เปลี่ยน → vault_key เปลี่ยน → vault เปิดไม่ได้ตลอดไป"""
    h = hashlib.sha256()
    base_dir = os.path.dirname(os.path.abspath(__file__))
    for filename in ["vault_main_gui.py", "game_library.py"]:
        path = os.path.join(base_dir, filename)
        with open(path, "rb") as f:
            h.update(f.read())
    return h.hexdigest()


def derive_vault_key(password: str, salt: bytes) -> Fernet:
    """vault_key = PBKDF2(password + source_fingerprint, salt, 480000 iterations)
    ต้องการทั้ง password ที่ถูกต้อง AND source code ที่ไม่ถูกดัดแปลง"""
    fingerprint = get_source_fingerprint()
    material = (password + fingerprint).encode()
    kdf = PBKDF2HMAC(
        algorithm=crypto_hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480_000,
    )
    return Fernet(base64.urlsafe_b64encode(kdf.derive(material)))


def derive_master_fernet(master_key_material: str) -> Fernet:
    """Fernet key จาก master_key ที่ได้จากการต่อ stage_keys ทั้งหมด"""
    key = hashlib.sha256(master_key_material.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def save_vault(data: dict, fernet: Fernet, salt: bytes):
    encrypted = fernet.encrypt(json.dumps(data).encode())
    with open(VAULT_FILE, "wb") as f:
        f.write(salt + encrypted)  # [32-byte salt][Fernet blob]


def load_vault(password: str):
    """Returns (config, salt, fernet) หรือ (None, None, None) ถ้า password/source ผิด"""
    if not os.path.exists(VAULT_FILE):
        return None, None, None
    with open(VAULT_FILE, "rb") as f:
        raw = f.read()
    if len(raw) < 33:
        return None, None, None
    salt, blob = raw[:32], raw[32:]
    try:
        fernet = derive_vault_key(password, salt)
        config = json.loads(fernet.decrypt(blob).decode())
        return config, salt, fernet
    except Exception:
        return None, None, None


# --- [ Attempt Counter ] ---

def _attempt_hmac_key() -> bytes:
    """HMAC key = SHA256(source_fingerprint) — ถ้า source เปลี่ยน counter ถูก invalidate"""
    return hashlib.sha256(get_source_fingerprint().encode()).digest()


def get_attempts_count() -> int:
    if not os.path.exists(ATTEMPT_FILE):
        return 0
    try:
        with open(ATTEMPT_FILE, "r") as f:
            obj = json.loads(f.read())
        count = int(obj["count"])
        expected = hmac.new(
            _attempt_hmac_key(), str(count).encode(), digestmod=hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected, obj["sig"]):
            return 0  # ถูกดัดแปลง → reset
        return count
    except Exception:
        return 0


def update_attempts_count(count: int):
    sig = hmac.new(
        _attempt_hmac_key(), str(count).encode(), digestmod=hashlib.sha256
    ).hexdigest()
    with open(ATTEMPT_FILE, "w") as f:
        f.write(json.dumps({"count": count, "sig": sig}))


# --- [ GUI Application ] ---

class VaultApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Master Vault System")
        self.root.geometry("500x420")
        self.current_password = None
        self.current_salt = None
        self.current_fernet = None
        self.config = None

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
        pass_entry = tk.Entry(self.root, show="*", width=30)
        pass_entry.pack(pady=5)

        tk.Label(self.root, text="ความลับที่ต้องการซ่อน:").pack()
        secret_entry = tk.Entry(self.root, width=30)
        secret_entry.pack(pady=5)

        status_lbl = tk.Label(self.root, text="", fg="blue")
        status_lbl.pack(pady=5)

        def btn_setup():
            pwd = pass_entry.get().strip()
            secret = secret_entry.get().strip()
            if not pwd or not secret:
                messagebox.showwarning("Warning", "กรุณากรอกข้อมูลให้ครบ")
                return

            status_lbl.config(text="⏳ กำลังสร้าง Vault... (อาจใช้เวลาสักครู่)")
            self.root.update()

            try:
                salt = os.urandom(32)
                all_games = sorted(
                    [f for n, f in inspect.getmembers(game_library, inspect.isfunction)
                     if n.startswith("game_")],
                    key=lambda f: f.__name__,
                )
                if not all_games:
                    messagebox.showerror("Error", "ไม่พบด่านใน game_library.py!")
                    status_lbl.config(text="")
                    return

                stage_keys = [secrets.token_urlsafe(16) for _ in all_games]
                master_key_material = "".join(stage_keys)

                master_fernet = derive_master_fernet(master_key_material)
                enc_treasure = master_fernet.encrypt(secret.encode()).decode()

                temp_fernet = derive_vault_key(pwd, salt)
                hidden_answers = [
                    temp_fernet.encrypt(k.encode()).decode() for k in stage_keys
                ]

                data = {
                    "version": 2,
                    "max_attempts": 5,
                    "stage_setup": [{"name": f.__name__} for f in all_games],
                    "hidden_answers": hidden_answers,
                    "encrypted_vault": enc_treasure,
                    "master_verification": hashlib.sha256(
                        master_key_material.encode()
                    ).hexdigest(),
                    "progress": [""] * len(all_games),
                }
                save_vault(data, temp_fernet, salt)
                update_attempts_count(0)
                messagebox.showinfo(
                    "Success",
                    f"✅ สร้างตู้เซฟสำเร็จ!\nจำนวนด่านทั้งหมด: {len(all_games)} ด่าน",
                )
                self.show_login_screen()

            except Exception as e:
                messagebox.showerror("Error", f"เกิดข้อผิดพลาด:\n{e}")
                status_lbl.config(text="")

        tk.Button(
            self.root, text="Create Vault", command=btn_setup,
            bg="lightblue", width=20,
        ).pack(pady=15)

    # --- หน้าจอ 2: Login ---
    def show_login_screen(self):
        self.clear_screen()
        self.fails = get_attempts_count()

        tk.Label(self.root, text="VAULT LOGIN", font=("Arial", 20, "bold")).pack(pady=30)
        tk.Label(self.root, text="ใส่ Master Password เพื่อเข้าสู่ระบบ").pack()

        pass_entry = tk.Entry(self.root, show="*", width=30)
        pass_entry.pack(pady=10)
        pass_entry.focus()

        status_lbl = tk.Label(self.root, text="", fg="blue")
        status_lbl.pack(pady=5)

        def btn_login():
            pwd = pass_entry.get()
            if not pwd:
                return

            status_lbl.config(text="⏳ กำลังตรวจสอบ...")
            self.root.update()

            config, salt, fernet = load_vault(pwd)

            if config is None:
                self.fails += 1
                update_attempts_count(self.fails)
                remaining = max(0, 5 - self.fails)
                messagebox.showerror(
                    "Error",
                    f"รหัสผิด หรือ Source Code ถูกดัดแปลง!\n"
                    f"โอกาสเหลืออีก: {remaining} ครั้ง",
                )
                if self.fails >= 5:
                    if os.path.exists(VAULT_FILE):
                        os.remove(VAULT_FILE)
                    messagebox.showerror("Destroyed", "ระบบทำลายตัวเอง!")
                    self.root.destroy()
                else:
                    status_lbl.config(text="")
                return

            max_allowed = config.get("max_attempts", 5)
            if self.fails >= max_allowed:
                if os.path.exists(VAULT_FILE):
                    os.remove(VAULT_FILE)
                if os.path.exists(ATTEMPT_FILE):
                    os.remove(ATTEMPT_FILE)
                messagebox.showerror("Destroyed", "คุณทำผิดเกินกำหนด ระบบทำลายตัวเอง!")
                self.root.destroy()
                return

            update_attempts_count(0)
            self.current_password = pwd
            self.current_salt = salt
            self.current_fernet = fernet
            self.config = config
            self.show_main_menu()

        self.root.bind("<Return>", lambda e: btn_login())
        tk.Button(
            self.root, text="Unlock", command=btn_login,
            bg="lightgreen", width=15,
        ).pack(pady=5)

    # --- หน้าจอ 3: Main Menu ---
    def show_main_menu(self):
        self.root.unbind("<Return>")
        self.clear_screen()
        cleared = len([p for p in self.config["progress"] if p != ""])
        total = len(self.config["progress"])

        tk.Label(self.root, text="🏰 VAULT MENU", font=("Arial", 20, "bold")).pack(pady=10)
        tk.Label(self.root, text=f"Progress: {cleared} / {total} ด่าน").pack(pady=5)

        frame = tk.Frame(self.root)
        frame.pack(pady=10)

        tk.Button(frame, text="[1] เล่นด่าน", width=28,
                  command=self.menu_play).pack(pady=2)
        tk.Button(frame, text="[2] ดู Inventory", width=28,
                  command=self.menu_inventory).pack(pady=2)
        tk.Button(frame, text="[3] เปิดตู้เซฟลับ", width=28,
                  command=self.menu_open_vault).pack(pady=2)
        tk.Button(frame, text="[4] เปลี่ยนรหัสผ่าน", width=28,
                  command=self.menu_change_pass).pack(pady=2)
        tk.Button(frame, text="[5] ตั้งค่าจำนวนครั้งที่กรอกผิด", width=28,
                  command=self.menu_set_attempts).pack(pady=2)
        tk.Button(frame, text="[0] ล็อกเอาท์", width=28,
                  command=self._logout).pack(pady=10)

    def _logout(self):
        self.current_password = None
        self.current_salt = None
        self.current_fernet = None
        self.config = None
        self.show_login_screen()

    # --- ฟังก์ชันเมนู ---
    def menu_play(self):
        total = len(self.config["progress"])
        num = simpledialog.askinteger(
            "Play", f"เลือกด่านที่ต้องการเล่น (1-{total}):",
            minvalue=1, maxvalue=total,
        )
        if not num:
            return

        idx = num - 1
        if self.config["progress"][idx] != "":
            messagebox.showinfo("Info", "ด่านนี้ผ่านไปแล้ว!")
            return

        func_name = self.config["stage_setup"][idx]["name"]
        func = getattr(game_library, func_name, None)
        if func is None:
            messagebox.showerror(
                "Error",
                f"ไม่พบด่าน '{func_name}' ใน game_library.py\n"
                "อาจมีการแก้ไข Source Code",
            )
            return

        self.clear_screen()
        game_frame = tk.Frame(self.root)
        game_frame.pack(expand=True, fill="both")

        def game_callback(is_win):
            if is_win:
                try:
                    stage_key = self.current_fernet.decrypt(
                        self.config["hidden_answers"][idx].encode()
                    ).decode()
                    self.config["progress"][idx] = stage_key
                    save_vault(self.config, self.current_fernet, self.current_salt)
                    messagebox.showinfo("Win!", "✅ บันทึกรหัสเข้าคลังแล้ว!")
                except InvalidToken:
                    messagebox.showerror(
                        "Decrypt Error",
                        "❌ ถอดรหัสล้มเหลว\nอาจมีการดัดแปลง Source Code",
                    )
            else:
                messagebox.showerror("Lose", "💀 น่าเสียดาย! ลองใหม่นะ")
            self.show_main_menu()

        func(game_frame, game_callback)

    def menu_inventory(self):
        lines = []
        for i, p in enumerate(self.config["progress"]):
            name = self.config["stage_setup"][i]["name"]
            status = "✅ ผ่านแล้ว" if p else "[ ยังไม่ได้รับ ]"
            lines.append(f"ด่าน {i + 1} ({name}): {status}")
        messagebox.showinfo("Inventory", "\n".join(lines))

    def menu_open_vault(self):
        keys = self.config["progress"]
        cleared = len([k for k in keys if k != ""])
        total = len(keys)

        if cleared < total:
            messagebox.showwarning("Failed", f"❌ ยังเล่นไม่ครบ! ({cleared}/{total} ด่าน)")
            return

        combined = "".join(keys)
        if (
            hashlib.sha256(combined.encode()).hexdigest()
            != self.config["master_verification"]
        ):
            messagebox.showerror("Error", "Master Key ไม่ถูกต้อง!")
            return

        try:
            master_fernet = derive_master_fernet(combined)
            decrypted = master_fernet.decrypt(
                self.config["encrypted_vault"].encode()
            ).decode()
            messagebox.showinfo("💎 SUCCESS!", f"ขุมทรัพย์คือ:\n\n{decrypted}")
        except Exception:
            messagebox.showerror("Error", "ถอดรหัสล้มเหลว!")

    def menu_change_pass(self):
        old_pass = simpledialog.askstring(
            "Verify", "ยืนยันตัวตน — ใส่รหัสผ่านเดิม:", show="*"
        )
        if not old_pass:
            return

        verify_config, _, _ = load_vault(old_pass)
        if verify_config is None:
            messagebox.showerror("Error", "รหัสผ่านเดิมไม่ถูกต้อง!")
            return

        new_pass = simpledialog.askstring(
            "New Password", "ใส่ Master Password ใหม่:", show="*"
        )
        if not new_pass:
            return
        confirm_pass = simpledialog.askstring(
            "Confirm", "ยืนยัน Master Password ใหม่:", show="*"
        )
        if new_pass != confirm_pass:
            messagebox.showerror("Error", "รหัสผ่านใหม่ไม่ตรงกัน!")
            return

        new_salt = os.urandom(32)
        new_fernet = derive_vault_key(new_pass, new_salt)
        self.current_password = new_pass
        self.current_salt = new_salt
        self.current_fernet = new_fernet
        save_vault(self.config, new_fernet, new_salt)
        messagebox.showinfo("Success", "✅ เปลี่ยนรหัสผ่านเรียบร้อย!")

    def menu_set_attempts(self):
        curr = self.config.get("max_attempts", 5)
        new_max = simpledialog.askinteger(
            "Settings",
            f"กำหนดจำนวนครั้งที่กรอกผิดได้\n(ปัจจุบัน: {curr})",
            minvalue=1,
            maxvalue=20,
        )
        if new_max:
            self.config["max_attempts"] = new_max
            save_vault(self.config, self.current_fernet, self.current_salt)
            messagebox.showinfo("Success", f"✅ ตั้งค่าเป็น {new_max} ครั้งเรียบร้อย!")


if __name__ == "__main__":
    root = tk.Tk()
    app = VaultApp(root)
    root.mainloop()
