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
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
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

# Vault file layout:
#   [4 bytes max_attempts (BE int)]
#   [32 bytes salt]
#   [12 bytes AES-GCM nonce]
#   [variable: AES-256-GCM ciphertext + 16-byte tag]
_HEADER_MAX_ATT = 4
_HEADER_SALT    = 32
_HEADER_NONCE   = 12
_HEADER_TOTAL   = _HEADER_MAX_ATT + _HEADER_SALT + _HEADER_NONCE  # 48


# --- [ Crypto Core ] ---

def get_source_fingerprint() -> str:
    """SHA-256 ของ vault_main_gui.py + game_library.py รวมกัน
    แก้ไขไฟล์ใดก็ตาม → fingerprint เปลี่ยน → key เปลี่ยน → vault เปิดไม่ได้ตลอดไป"""
    h = hashlib.sha256()
    base_dir = os.path.dirname(os.path.abspath(__file__))
    for filename in ["vault_main_gui.py", "game_library.py"]:
        with open(os.path.join(base_dir, filename), "rb") as f:
            h.update(f.read())
    return h.hexdigest()


def derive_key(password: str, salt: bytes) -> bytes:
    """AES-256 key = Scrypt(password + source_fingerprint, salt)
    Scrypt เป็น memory-hard — ต้านทาน GPU brute-force ได้ดีกว่า PBKDF2"""
    fingerprint = get_source_fingerprint()
    material = (password + fingerprint).encode()
    kdf = Scrypt(salt=salt, length=32, n=2**15, r=8, p=1)
    return kdf.derive(material)


def _aes_encrypt(plaintext: bytes, key: bytes) -> tuple[bytes, bytes]:
    """AES-256-GCM encrypt → (nonce, ciphertext+tag)"""
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, plaintext, None)
    return nonce, ct


def _aes_decrypt(nonce: bytes, ciphertext: bytes, key: bytes) -> bytes:
    """AES-256-GCM decrypt → plaintext  (raises on bad key/tampered data)"""
    return AESGCM(key).decrypt(nonce, ciphertext, None)


def save_vault(data: dict, key: bytes, salt: bytes):
    max_att = data.get("max_attempts", 5)
    nonce, ct = _aes_encrypt(json.dumps(data).encode(), key)
    with open(VAULT_FILE, "wb") as f:
        f.write(max_att.to_bytes(_HEADER_MAX_ATT, "big") + salt + nonce + ct)


def load_vault(password: str):
    """Returns (config, salt, key) หรือ (None, None, None) ถ้า password/source ผิด"""
    if not os.path.exists(VAULT_FILE):
        return None, None, None
    with open(VAULT_FILE, "rb") as f:
        raw = f.read()
    if len(raw) < _HEADER_TOTAL + 1:
        return None, None, None
    salt  = raw[_HEADER_MAX_ATT : _HEADER_MAX_ATT + _HEADER_SALT]
    nonce = raw[_HEADER_MAX_ATT + _HEADER_SALT : _HEADER_TOTAL]
    ct    = raw[_HEADER_TOTAL:]
    try:
        key    = derive_key(password, salt)
        config = json.loads(_aes_decrypt(nonce, ct, key).decode())
        return config, salt, key
    except Exception:
        return None, None, None


def read_max_attempts() -> int:
    """อ่าน max_attempts จาก header ของ vault โดยไม่ต้องใช้ password"""
    if not os.path.exists(VAULT_FILE):
        return 5
    with open(VAULT_FILE, "rb") as f:
        header = f.read(_HEADER_MAX_ATT)
    if len(header) < _HEADER_MAX_ATT:
        return 5
    val = int.from_bytes(header, "big")
    return val if 1 <= val <= 20 else 5


def encrypt_item(text: str, key: bytes) -> str:
    """Encrypt a single string item ด้วย AES-256-GCM → base64 string"""
    nonce, ct = _aes_encrypt(text.encode(), key)
    return base64.b64encode(nonce + ct).decode()


def decrypt_item(encoded: str, key: bytes) -> str:
    """Decrypt an item encrypted by encrypt_item"""
    raw   = base64.b64decode(encoded)
    nonce = raw[:_HEADER_NONCE]
    ct    = raw[_HEADER_NONCE:]
    return _aes_decrypt(nonce, ct, key).decode()


# --- [ Attempt Counter ] ---

def _attempt_hmac_key() -> bytes:
    """HMAC key = SHA-256(source_fingerprint) — แก้ source → HMAC ใช้ไม่ได้"""
    return hashlib.sha256(get_source_fingerprint().encode()).digest()


def get_attempts_count() -> int:
    if not os.path.exists(ATTEMPT_FILE):
        return 0  # ตรวจ tamper ก่อนแล้วใน __init__ ทำให้ถึงนี่ได้เฉพาะ fresh install
    try:
        with open(ATTEMPT_FILE, "r") as f:
            obj = json.loads(f.read())
        count    = int(obj["count"])
        expected = hmac.new(
            _attempt_hmac_key(), str(count).encode(), digestmod=hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected, obj["sig"]):
            return read_max_attempts()  # HMAC ผิด = ถูกดัดแปลง → ใช้ค่าสูงสุด
        return count
    except Exception:
        return read_max_attempts() if os.path.exists(VAULT_FILE) else 0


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
        self.current_salt     = None
        self.current_key      = None
        self.config           = None

        # Tamper detection: vault มีอยู่แต่ .sys_log หายไป = ผิดปกติ
        if os.path.exists(VAULT_FILE) and not os.path.exists(ATTEMPT_FILE):
            messagebox.showerror(
                "Security Alert",
                "⚠️ ตรวจพบการดัดแปลงระบบ!\n"
                "ไฟล์ล็อกถูกลบ — Vault ถูกทำลายเพื่อความปลอดภัย",
            )
            os.remove(VAULT_FILE)
            self.show_setup_screen()
            return

        self.fails = get_attempts_count()
        if self.fails >= read_max_attempts() and not os.path.exists(VAULT_FILE):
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
            pwd    = pass_entry.get().strip()
            secret = secret_entry.get().strip()
            if not pwd or not secret:
                messagebox.showwarning("Warning", "กรุณากรอกข้อมูลให้ครบ")
                return

            status_lbl.config(text="⏳ กำลังสร้าง Vault... (อาจใช้เวลาสักครู่)")
            self.root.update()

            try:
                salt      = os.urandom(_HEADER_SALT)
                all_games = sorted(
                    [f for n, f in inspect.getmembers(game_library, inspect.isfunction)
                     if n.startswith("game_")],
                    key=lambda f: f.__name__,
                )
                if not all_games:
                    messagebox.showerror("Error", "ไม่พบด่านใน game_library.py!")
                    status_lbl.config(text="")
                    return

                stage_keys         = [secrets.token_urlsafe(16) for _ in all_games]
                master_key_material = "".join(stage_keys)

                # Encrypt secret word with master key (AES-256-GCM)
                master_key  = hashlib.sha256(master_key_material.encode()).digest()
                nonce_m, ct_m = _aes_encrypt(secret.encode(), master_key)
                enc_treasure = base64.b64encode(nonce_m + ct_m).decode()

                # Encrypt each stage key with vault key
                vault_key      = derive_key(pwd, salt)
                hidden_answers = [encrypt_item(k, vault_key) for k in stage_keys]

                data = {
                    "version":             2,
                    "max_attempts":        5,
                    "stage_setup":         [{"name": f.__name__} for f in all_games],
                    "hidden_answers":      hidden_answers,
                    "encrypted_vault":     enc_treasure,
                    "master_verification": hashlib.sha256(master_key_material.encode()).hexdigest(),
                    "progress":            [""] * len(all_games),
                }
                save_vault(data, vault_key, salt)
                update_attempts_count(0)
                messagebox.showinfo(
                    "Success",
                    f"✅ สร้างตู้เซฟสำเร็จ!\nจำนวนด่านทั้งหมด: {len(all_games)} ด่าน\n"
                    f"การเข้ารหัส: AES-256-GCM + Scrypt",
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
        self.fails   = get_attempts_count()
        max_allowed  = read_max_attempts()
        remaining    = max(0, max_allowed - self.fails)

        tk.Label(self.root, text="VAULT LOGIN", font=("Arial", 20, "bold")).pack(pady=30)
        tk.Label(self.root, text="ใส่ Master Password เพื่อเข้าสู่ระบบ").pack()
        tk.Label(self.root, text=f"โอกาสเหลืออีก: {remaining} ครั้ง", fg="gray").pack()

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

            config, salt, key = load_vault(pwd)
            max_now = read_max_attempts()  # อ่านจาก vault header เสมอ

            if config is None:
                self.fails += 1
                update_attempts_count(self.fails)
                left = max(0, max_now - self.fails)
                messagebox.showerror(
                    "Error",
                    f"รหัสผิด หรือ Source Code ถูกดัดแปลง!\n"
                    f"โอกาสเหลืออีก: {left} ครั้ง",
                )
                if self.fails >= max_now:
                    if os.path.exists(VAULT_FILE):  os.remove(VAULT_FILE)
                    if os.path.exists(ATTEMPT_FILE): os.remove(ATTEMPT_FILE)
                    messagebox.showerror("Destroyed", "ระบบทำลาย Vault แล้ว!")
                    self.root.destroy()
                else:
                    status_lbl.config(text="")
                    self.show_login_screen()
                return

            if self.fails >= max_now:
                if os.path.exists(VAULT_FILE):  os.remove(VAULT_FILE)
                if os.path.exists(ATTEMPT_FILE): os.remove(ATTEMPT_FILE)
                messagebox.showerror("Destroyed", "คุณทำผิดเกินกำหนด ระบบทำลาย Vault แล้ว!")
                self.root.destroy()
                return

            update_attempts_count(0)
            self.current_password = pwd
            self.current_salt     = salt
            self.current_key      = key
            self.config           = config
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
        total   = len(self.config["progress"])

        tk.Label(self.root, text="🏰 VAULT MENU", font=("Arial", 20, "bold")).pack(pady=10)
        tk.Label(self.root, text=f"Progress: {cleared} / {total} ด่าน").pack(pady=5)

        frame = tk.Frame(self.root)
        frame.pack(pady=10)

        tk.Button(frame, text="[1] เล่นด่าน",                    width=30, command=self.menu_play).pack(pady=2)
        tk.Button(frame, text="[2] ดู Inventory",                width=30, command=self.menu_inventory).pack(pady=2)
        tk.Button(frame, text="[3] เปิดตู้เซฟลับ",              width=30, command=self.menu_open_vault).pack(pady=2)
        tk.Button(frame, text="[4] เปลี่ยนรหัสผ่าน",           width=30, command=self.menu_change_pass).pack(pady=2)
        tk.Button(frame, text="[5] ตั้งค่าจำนวนครั้งที่กรอกผิด", width=30, command=self.menu_set_attempts).pack(pady=2)
        tk.Button(frame, text="[0] ล็อกเอาท์",                  width=30, command=self._logout).pack(pady=10)

    def _logout(self):
        self.current_password = None
        self.current_salt     = None
        self.current_key      = None
        self.config           = None
        self.show_login_screen()

    # --- ฟังก์ชันเมนู ---
    def menu_play(self):
        total = len(self.config["progress"])
        num   = simpledialog.askinteger(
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
        func      = getattr(game_library, func_name, None)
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
                    stage_key = decrypt_item(
                        self.config["hidden_answers"][idx], self.current_key
                    )
                    self.config["progress"][idx] = stage_key
                    save_vault(self.config, self.current_key, self.current_salt)
                    messagebox.showinfo("Win!", "✅ บันทึกรหัสเข้าคลังแล้ว!")
                except Exception:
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
            name   = self.config["stage_setup"][i]["name"]
            status = "✅ ผ่านแล้ว" if p else "[ ยังไม่ได้รับ ]"
            lines.append(f"ด่าน {i + 1} ({name}): {status}")
        messagebox.showinfo("Inventory", "\n".join(lines))

    def menu_open_vault(self):
        keys    = self.config["progress"]
        cleared = len([k for k in keys if k != ""])
        total   = len(keys)

        if cleared < total:
            messagebox.showwarning("Failed", f"❌ ยังเล่นไม่ครบ! ({cleared}/{total} ด่าน)")
            return

        combined = "".join(keys)
        if hashlib.sha256(combined.encode()).hexdigest() != self.config["master_verification"]:
            messagebox.showerror("Error", "Master Key ไม่ถูกต้อง!")
            return

        try:
            master_key = hashlib.sha256(combined.encode()).digest()
            raw        = base64.b64decode(self.config["encrypted_vault"])
            nonce, ct  = raw[:_HEADER_NONCE], raw[_HEADER_NONCE:]
            decrypted  = _aes_decrypt(nonce, ct, master_key).decode()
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

        new_pass = simpledialog.askstring("New Password", "ใส่ Master Password ใหม่:", show="*")
        if not new_pass:
            return
        confirm_pass = simpledialog.askstring("Confirm", "ยืนยัน Master Password ใหม่:", show="*")
        if new_pass != confirm_pass:
            messagebox.showerror("Error", "รหัสผ่านใหม่ไม่ตรงกัน!")
            return

        new_salt = os.urandom(_HEADER_SALT)
        new_key  = derive_key(new_pass, new_salt)

        # Re-encrypt hidden_answers ด้วย key ใหม่
        try:
            new_hidden = []
            for enc in self.config["hidden_answers"]:
                stage_key = decrypt_item(enc, self.current_key)
                new_hidden.append(encrypt_item(stage_key, new_key))
            self.config["hidden_answers"] = new_hidden
        except Exception:
            messagebox.showerror("Error", "เกิดข้อผิดพลาดในการเปลี่ยนรหัส!")
            return

        self.current_password = new_pass
        self.current_salt     = new_salt
        self.current_key      = new_key
        save_vault(self.config, new_key, new_salt)
        messagebox.showinfo("Success", "✅ เปลี่ยนรหัสผ่านเรียบร้อย!")

    def menu_set_attempts(self):
        curr    = self.config.get("max_attempts", 5)
        new_max = simpledialog.askinteger(
            "Settings",
            f"กำหนดจำนวนครั้งที่กรอกผิดได้\n(ปัจจุบัน: {curr})",
            minvalue=1, maxvalue=20,
        )
        if new_max:
            self.config["max_attempts"] = new_max
            save_vault(self.config, self.current_key, self.current_salt)
            messagebox.showinfo("Success", f"✅ ตั้งค่าเป็น {new_max} ครั้งเรียบร้อย!")


if __name__ == "__main__":
    root = tk.Tk()
    app  = VaultApp(root)
    root.mainloop()
