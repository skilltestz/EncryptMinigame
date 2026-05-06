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