import tkinter as tk
import random

def game_number_guessing(frame, on_complete):
    """STAGE 1: เกมทายเลข (GUI Version)"""
    target = random.randint(1, 5)

    tk.Label(frame, text="ด่าน 1: ทายเลขนำโชค", font=("Arial", 16, "bold")).pack(pady=20)
    tk.Label(frame, text="ทายเลขตั้งแต่ 1 ถึง 5").pack()
    
    entry = tk.Entry(frame, font=("Arial", 14), justify="center")
    entry.pack(pady=10)
    
    result_lbl = tk.Label(frame, text="", font=("Arial", 12))
    result_lbl.pack(pady=10)

    def check_answer():
        ans = entry.get()
        if ans == str(target):
            result_lbl.config(text="✨ ถูกต้อง!", fg="green")
            # หน่วงเวลา 1 วินาทีให้เห็นข้อความ แล้วค่อยบอก vault_main ว่าชนะ (True)
            frame.after(1000, lambda: on_complete(True))
        else:
            result_lbl.config(text=f"❌ ผิด! คำตอบคือ {target}", fg="red")
            # บอก vault_main ว่าแพ้ (False)
            frame.after(1000, lambda: on_complete(False))

    tk.Button(frame, text="ส่งคำตอบ", command=check_answer, bg="lightyellow").pack()


def game_rock_paper_scissors(frame, on_complete):
    """STAGE 2: เป่ายิ้งฉุบ (GUI Version)"""
    tk.Label(frame, text="ด่าน 2: ศึกเป่ายิ้งฉุบ", font=("Arial", 16, "bold")).pack(pady=20)
    
    result_lbl = tk.Label(frame, text="เลือกอาวุธของคุณ!", font=("Arial", 12))
    result_lbl.pack(pady=10)

    btn_frame = tk.Frame(frame)
    btn_frame.pack()

    options = {"ค้อน": "กรรไกร", "กรรไกร": "กระดาษ", "กระดาษ": "ค้อน"}

    def play(player_choice):
        # ปิดปุ่มกันกดซ้ำ
        for w in btn_frame.winfo_children(): w.config(state="disabled")
        
        ai_choice = random.choice(list(options.keys()))
        if player_choice == ai_choice:
            result_lbl.config(text=f"คุณ: {player_choice} | AI: {ai_choice}\n🤝 เสมอ! ลองใหม่", fg="blue")
            # ถ้าเสมอ เปิดปุ่มให้กดใหม่
            frame.after(1500, lambda: [w.config(state="normal") for w in btn_frame.winfo_children()])
        elif options[player_choice] == ai_choice:
            result_lbl.config(text=f"คุณ: {player_choice} | AI: {ai_choice}\n🔥 คุณชนะ!", fg="green")
            frame.after(1500, lambda: on_complete(True))
        else:
            result_lbl.config(text=f"คุณ: {player_choice} | AI: {ai_choice}\n💀 AI ชนะ!", fg="red")
            frame.after(1500, lambda: on_complete(False))

    tk.Button(btn_frame, text="✊ ค้อน", width=10, command=lambda: play("ค้อน")).pack(side="left", padx=5)
    tk.Button(btn_frame, text="✌️ กรรไกร", width=10, command=lambda: play("กรรไกร")).pack(side="left", padx=5)
    tk.Button(btn_frame, text="🖐️ กระดาษ", width=10, command=lambda: play("กระดาษ")).pack(side="left", padx=5)

def game_snake_challenge(frame, on_complete):
    """STAGE 3: เกมงู (เป้าหมาย 800 แต้ม)"""
    import tkinter as tk
    import random

    # 1. วาด UI ส่วนหัว
    tk.Label(frame, text="ด่าน 3: สเนคพิฆาต 🐍", font=("Arial", 16, "bold")).pack(pady=5)
    score_lbl = tk.Label(frame, text="แต้ม: 0 / 800", font=("Arial", 14, "bold"), fg="blue")
    score_lbl.pack()

    # 2. ตั้งค่ากระดานเกม (Canvas)
    WIDTH, HEIGHT = 400, 300
    CELL_SIZE = 20
    canvas = tk.Canvas(frame, bg="black", width=WIDTH, height=HEIGHT)
    canvas.pack(pady=5)
    tk.Label(frame, text="ใช้ปุ่มลูกศร ⬆️⬇️⬅️➡️ เพื่อบังคับงู", font=("Arial", 10)).pack()

    # 3. ตัวแปรสถานะเกม
    snake = [(100, 100), (80, 100), (60, 100)] # งูเริ่มต้น 3 ข้อ
    direction = "Right"
    score = 0
    game_over_flag = False

    def place_food():
        while True:
            x = random.randint(0, (WIDTH // CELL_SIZE) - 1) * CELL_SIZE
            y = random.randint(0, (HEIGHT // CELL_SIZE) - 1) * CELL_SIZE
            if (x, y) not in snake:
                return (x, y)
    
    food_pos = place_food()
    # วาดอาหารชิ้นแรก
    food_rect = canvas.create_rectangle(food_pos[0], food_pos[1], 
                                        food_pos[0]+CELL_SIZE, food_pos[1]+CELL_SIZE, fill="red")

    # 4. ระบบบังคับทิศทาง
    def change_direction(event):
        nonlocal direction
        if event.keysym == "Up" and direction != "Down": direction = "Up"
        elif event.keysym == "Down" and direction != "Up": direction = "Down"
        elif event.keysym == "Left" and direction != "Right": direction = "Left"
        elif event.keysym == "Right" and direction != "Left": direction = "Right"

    # ผูกปุ่มกดเข้ากับหน้าต่างหลัก
    top_window = frame.winfo_toplevel()
    top_window.bind("<KeyPress>", change_direction)

    # 5. ลูปเกม (หัวใจหลักที่ทำให้งูขยับ)
    def game_loop():
        nonlocal score, food_pos, game_over_flag

        if game_over_flag: return

        # คำนวณตำแหน่งหัวงูใหม่
        head_x, head_y = snake[0]
        if direction == "Up": head_y -= CELL_SIZE
        elif direction == "Down": head_y += CELL_SIZE
        elif direction == "Left": head_x -= CELL_SIZE
        elif direction == "Right": head_x += CELL_SIZE

        new_head = (head_x, head_y)

        # เช็คการชน (ชนกำแพง หรือ ชนตัวเอง)
        if (head_x < 0 or head_x >= WIDTH or 
            head_y < 0 or head_y >= HEIGHT or 
            new_head in snake):
            game_over_flag = True
            canvas.create_text(WIDTH/2, HEIGHT/2, text="GAME OVER", fill="red", font=("Arial", 28, "bold"))
            top_window.unbind("<KeyPress>") # ยกเลิกรับปุ่มกด
            frame.after(2000, lambda: on_complete(False)) # ส่งค่าแพ้
            return

        # เดินหน้างู (แทรกหัวใหม่)
        snake.insert(0, new_head)

        # เช็คการกินอาหาร
        if new_head == food_pos:
            score += 10
            score_lbl.config(text=f"แต้ม: {score} / 800")
            
            # ชนะเกม!
            if score >= 800:
                game_over_flag = True
                canvas.create_text(WIDTH/2, HEIGHT/2, text="✨ YOU WIN! ✨", fill="lime", font=("Arial", 28, "bold"))
                top_window.unbind("<KeyPress>")
                frame.after(2000, lambda: on_complete(True)) # ส่งค่าชนะ
                return
            
            # วางอาหารชิ้นใหม่
            food_pos = place_food()
            canvas.coords(food_rect, food_pos[0], food_pos[1], food_pos[0]+CELL_SIZE, food_pos[1]+CELL_SIZE)
        else:
            # ถ้าไม่ได้กิน ให้ตัดหางออก (งูจะยาวเท่าเดิม)
            snake.pop()

        # วาดงูใหม่ทั้งหมด
        canvas.delete("snake")
        for x, y in snake:
            canvas.create_rectangle(x, y, x+CELL_SIZE, y+CELL_SIZE, fill="lime", outline="darkgreen", tags="snake")

        # เรียกตัวเองซ้ำทุกๆ 100 มิลลิวินาที (ความเร็วงู)
        frame.after(100, game_loop)

    # เริ่มเกม
    game_loop()


def game_math_quiz(frame, on_complete):
    """STAGE 4: แก้โจทย์คณิตศาสตร์ (ต้องตอบถูก 3 ข้อติดต่อกัน)"""
    import random
    import tkinter as tk

    TOTAL_Q = 3
    current = [0]
    done    = [False]

    def make_question():
        a, b = random.randint(1, 20), random.randint(1, 20)
        op   = random.choice(["+", "-", "×"])
        ans  = a + b if op == "+" else (a - b if op == "-" else a * b)
        return f"{a} {op} {b}", ans

    questions = [make_question() for _ in range(TOTAL_Q)]

    tk.Label(frame, text="ด่าน 4: นักคณิตศาสตร์ 🧮", font=("Arial", 16, "bold")).pack(pady=10)
    progress_lbl = tk.Label(frame, text=f"ข้อ 1 / {TOTAL_Q}", font=("Arial", 11), fg="gray")
    progress_lbl.pack()

    question_lbl = tk.Label(
        frame, text=f"{questions[0][0]}  =  ?",
        font=("Arial", 22, "bold"), fg="blue",
    )
    question_lbl.pack(pady=10)

    entry = tk.Entry(frame, font=("Arial", 16), justify="center", width=10)
    entry.pack(pady=5)
    entry.focus()

    result_lbl = tk.Label(frame, text="", font=("Arial", 12))
    result_lbl.pack(pady=5)

    top = frame.winfo_toplevel()

    def finish(win):
        if done[0]: return
        done[0] = True
        top.unbind("<Return>")
        frame.after(1000, lambda: on_complete(win))

    def check(event=None):
        if done[0]: return
        idx = current[0]
        try:
            user_ans = int(entry.get().strip())
        except ValueError:
            result_lbl.config(text="กรุณากรอกตัวเลข!", fg="orange")
            return

        _, correct = questions[idx]
        if user_ans == correct:
            current[0] += 1
            if current[0] >= TOTAL_Q:
                result_lbl.config(text="✨ ถูกทุกข้อ! ยอดเยี่ยม!", fg="green")
                finish(True)
            else:
                result_lbl.config(text="✅ ถูก! ข้อต่อไป...", fg="green")
                progress_lbl.config(text=f"ข้อ {current[0] + 1} / {TOTAL_Q}")
                question_lbl.config(text=f"{questions[current[0]][0]}  =  ?")
                entry.delete(0, "end")
                frame.after(600, lambda: result_lbl.config(text=""))
        else:
            result_lbl.config(text=f"❌ ผิด! คำตอบคือ {correct}", fg="red")
            finish(False)

    top.bind("<Return>", check)
    tk.Button(frame, text="ส่งคำตอบ", command=check, bg="lightyellow", width=14).pack()


def game_memory_sequence(frame, on_complete):
    """STAGE 5: Simon Says — จำลำดับสี 5 รอบ"""
    import random
    import tkinter as tk

    COLORS      = ["red", "blue", "green", "yellow"]
    COLOR_LABEL = {"red": "แดง", "blue": "น้ำเงิน", "green": "เขียว", "yellow": "เหลือง"}
    WIN_ROUNDS  = 5

    sequence   = []
    user_input = []
    done       = [False]

    tk.Label(frame, text="ด่าน 5: Simon Says 🎨", font=("Arial", 16, "bold")).pack(pady=10)
    status_lbl = tk.Label(frame, text="กำลังโหลด...", font=("Arial", 12))
    status_lbl.pack(pady=5)
    round_lbl = tk.Label(frame, text="", font=("Arial", 11), fg="gray")
    round_lbl.pack()

    btn_frame = tk.Frame(frame)
    btn_frame.pack(pady=10)

    buttons = {}
    for color in COLORS:
        b = tk.Button(
            btn_frame, bg=color, activebackground=color,
            width=8, height=3, state="disabled", relief="raised",
        )
        b.pack(side="left", padx=5)
        buttons[color] = b

    def set_buttons(enabled):
        for b in buttons.values():
            b.config(state="normal" if enabled else "disabled")

    def flash_sequence():
        if done[0]: return
        status_lbl.config(text="👀 จำลำดับนี้ไว้!", fg="blue")
        round_lbl.config(text=f"รอบที่ {len(sequence)} / {WIN_ROUNDS}")
        set_buttons(False)

        def show(idx):
            if done[0] or idx >= len(sequence):
                frame.after(400, enable_input)
                return
            c = sequence[idx]
            buttons[c].config(relief="sunken", bg="white")
            frame.after(450, lambda: (
                buttons[c].config(relief="raised", bg=c),
                frame.after(200, lambda: show(idx + 1)),
            ))

        show(0)

    def enable_input():
        if done[0]: return
        user_input.clear()
        status_lbl.config(text=f"🖱️ กดตามลำดับ ({len(sequence)} ครั้ง)", fg="darkgreen")
        for c, b in buttons.items():
            b.config(state="normal", command=lambda col=c: handle_click(col))

    def handle_click(color):
        if done[0]: return
        user_input.append(color)
        buttons[color].config(relief="sunken")
        frame.after(150, lambda: buttons[color].config(relief="raised"))

        pos = len(user_input) - 1
        if user_input[pos] != sequence[pos]:
            done[0] = True
            status_lbl.config(text="❌ ผิด! ลำดับไม่ถูกต้อง", fg="red")
            set_buttons(False)
            frame.after(1500, lambda: on_complete(False))
            return

        if len(user_input) == len(sequence):
            if len(sequence) >= WIN_ROUNDS:
                done[0] = True
                status_lbl.config(text="✨ ผ่านแล้ว! ความจำเยี่ยม!", fg="green")
                set_buttons(False)
                frame.after(1200, lambda: on_complete(True))
            else:
                status_lbl.config(text="✅ ถูก! รอบต่อไป...", fg="green")
                set_buttons(False)
                sequence.append(random.choice(COLORS))
                frame.after(1000, flash_sequence)

    sequence.append(random.choice(COLORS))
    frame.after(800, flash_sequence)


def game_typing_speed(frame, on_complete):
    """STAGE 6: พิมพ์ข้อความตามที่กำหนดภายใน 30 วินาที"""
    import random
    import tkinter as tk

    PHRASES = [
        "VAULT IS SECURE",
        "MASTER KEY UNLOCK",
        "SECRET WORD HIDDEN",
        "PYTHON IS AWESOME",
        "GAME OVER VICTORY",
    ]
    target     = random.choice(PHRASES)
    TIME_LIMIT = 30
    done       = [False]
    remaining  = [TIME_LIMIT]

    tk.Label(frame, text="ด่าน 6: พิมพ์ให้เร็ว! ⌨️", font=("Arial", 16, "bold")).pack(pady=10)
    tk.Label(frame, text="พิมพ์ข้อความด้านล่างให้ถูกต้องภายในเวลา 30 วินาที").pack()

    tk.Label(
        frame, text=target, font=("Arial", 20, "bold"), fg="blue",
        relief="sunken", padx=12, pady=6,
    ).pack(pady=10)

    timer_lbl = tk.Label(frame, text=f"⏱ {TIME_LIMIT}s", font=("Arial", 13, "bold"), fg="green")
    timer_lbl.pack()

    entry = tk.Entry(frame, font=("Arial", 14), width=28)
    entry.pack(pady=8)
    entry.focus()

    result_lbl = tk.Label(frame, text="", font=("Arial", 12))
    result_lbl.pack()

    def countdown():
        if done[0]: return
        remaining[0] -= 1
        if remaining[0] <= 0:
            done[0] = True
            timer_lbl.config(text="⏱ 0s", fg="red")
            entry.config(state="disabled")
            result_lbl.config(text="❌ หมดเวลา!", fg="red")
            frame.after(1500, lambda: on_complete(False))
        else:
            color = "red" if remaining[0] <= 10 else "orange" if remaining[0] <= 20 else "green"
            timer_lbl.config(text=f"⏱ {remaining[0]}s", fg=color)
            frame.after(1000, countdown)

    def check(event=None):
        if done[0]: return
        if entry.get().strip().upper() == target:
            done[0] = True
            entry.config(state="disabled")
            result_lbl.config(text="✨ ถูกต้อง! ยอดเยี่ยม!", fg="green")
            frame.after(1000, lambda: on_complete(True))

    entry.bind("<Return>", check)
    tk.Button(frame, text="ส่ง", command=check, bg="lightyellow", width=10).pack()
    frame.after(1000, countdown)