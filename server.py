import socket
import threading
import json
import tkinter as tk

# ============================================================
# CONFIGURATION
# ============================================================
HOST = "0.0.0.0"
PORT = 5555

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip

# ============================================================
# DARK THEME COLORS
# ============================================================
BG_DARK = "#1e1e2e"
BG_MEDIUM = "#282840"
BG_LIGHT = "#313150"
BG_ENTRY = "#3b3b5c"
FG_TEXT = "#e0e0f0"
FG_DIM = "#8888aa"
ACCENT = "#7c6ff7"
ACCENT_HOVER = "#9b8aff"
DANGER = "#e05566"
CANVAS_BG = "#2b2b3d"
CHAT_BG = "#232338"
BORDER_COLOR = "#3d3d5c"

# ============================================================
# NETWORKING
# ============================================================
clients = []
lock = threading.Lock()

def broadcast(message, sender_socket=None):
    data = json.dumps(message).encode("utf-8") + b"\n"
    with lock:
        for client in clients[:]:
            if client != sender_socket:
                try:
                    client.sendall(data)
                except:
                    clients.remove(client)

def handle_client(client_socket, addr):
    print(f"[+] Peer connected: {addr}")
    with lock:
        clients.append(client_socket)

    buffer = ""
    try:
        while True:
            data = client_socket.recv(4096)
            if not data:
                break
            buffer += data.decode("utf-8")

            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                if not line.strip():
                    continue
                message = json.loads(line)

                if message["type"] == "draw":
                    canvas.after(0, draw_on_canvas, message)
                elif message["type"] == "chat":
                    canvas.after(0, show_chat_message, message)
                elif message["type"] == "cursor":
                    canvas.after(0, show_remote_cursor, message)
                elif message["type"] == "clear":
                    canvas.after(0, handle_clear)

                broadcast(message, sender_socket=client_socket)
    except:
        pass
    finally:
        print(f"[-] Peer disconnected: {addr}")
        with lock:
            if client_socket in clients:
                clients.remove(client_socket)
        client_socket.close()

def start_server():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.listen(5)

    my_ip = get_local_ip()
    print(f"[*] Server started on {my_ip}:{PORT}")
    print(f"[*] Tell the other peer to run:  python client.py {my_ip}")

    while True:
        client_socket, addr = server_socket.accept()
        thread = threading.Thread(target=handle_client, args=(client_socket, addr), daemon=True)
        thread.start()

def send_to_all_clients(message):
    broadcast(message)

# ============================================================
# GUI LOGIC
# ============================================================
prev_x = None
prev_y = None
current_color = "#ffffff"
brush_size = 3

COLORS = ["#ffffff", "#ff4d6a", "#4dabff", "#4dff91", "#ffaa4d", "#c084fc", "#ff6b9d", "#ffd700"]

def on_mouse_press(event):
    global prev_x, prev_y
    prev_x, prev_y = event.x, event.y

def on_mouse_drag(event):
    global prev_x, prev_y
    if prev_x is None:
        return
    x, y = event.x, event.y
    canvas.create_line(prev_x, prev_y, x, y, fill=current_color, width=brush_size,
                       capstyle=tk.ROUND, smooth=True)
    message = {"type": "draw", "x1": prev_x, "y1": prev_y, "x2": x, "y2": y,
               "color": current_color, "width": brush_size}
    send_to_all_clients(message)
    prev_x, prev_y = x, y

def on_mouse_release(event):
    global prev_x, prev_y
    prev_x, prev_y = None, None

def on_mouse_move(event):
    message = {"type": "cursor", "x": event.x, "y": event.y, "name": "Server"}
    send_to_all_clients(message)

def draw_on_canvas(msg):
    canvas.create_line(msg["x1"], msg["y1"], msg["x2"], msg["y2"],
                       fill=msg["color"], width=msg["width"], capstyle=tk.ROUND, smooth=True)

remote_cursor_id = None
remote_cursor_label_id = None

def show_remote_cursor(msg):
    global remote_cursor_id, remote_cursor_label_id
    if remote_cursor_id:
        canvas.delete(remote_cursor_id)
    if remote_cursor_label_id:
        canvas.delete(remote_cursor_label_id)
    x, y = msg["x"], msg["y"]
    r = 6
    remote_cursor_id = canvas.create_oval(x - r, y - r, x + r, y + r,
                                           fill="#ff4d6a", outline="#ff6b8a", width=2)
    remote_cursor_label_id = canvas.create_text(x + 14, y - 14, text=msg.get("name", "Peer"),
                                                 fill="#ff4d6a", font=("Arial", 9, "bold"), anchor="w")

def pick_color(color):
    global current_color
    current_color = color
    for btn, c in color_buttons:
        if c == current_color:
            btn.config(highlightbackground=ACCENT, highlightthickness=3, relief=tk.FLAT)
        else:
            btn.config(highlightbackground=BG_MEDIUM, highlightthickness=1, relief=tk.FLAT)

def clear_canvas():
    canvas.delete("all")
    message = {"type": "clear"}
    send_to_all_clients(message)

def handle_clear():
    canvas.delete("all")

def send_chat(event=None):
    text = chat_entry.get().strip()
    if not text:
        return
    chat_entry.delete(0, tk.END)
    show_chat_message({"name": "You", "text": text})
    message = {"type": "chat", "name": "Server", "text": text}
    send_to_all_clients(message)

def show_chat_message(msg):
    chat_log.config(state=tk.NORMAL)
    name = msg["name"]
    text = msg["text"]
    chat_log.insert(tk.END, f"{name}", "name")
    chat_log.insert(tk.END, f": {text}\n", "message")
    chat_log.see(tk.END)
    chat_log.config(state=tk.DISABLED)

# ============================================================
# BUILD THE WINDOW
# ============================================================
root = tk.Tk()
root.title("P2P Whiteboard - Server (Host)")
root.configure(bg=BG_DARK)

# --- Title bar ---
title_bar = tk.Frame(root, bg=BG_DARK, pady=8, padx=15)
title_bar.pack(side=tk.TOP, fill=tk.X)

tk.Label(title_bar, text="P2P Whiteboard", font=("Arial", 16, "bold"),
         bg=BG_DARK, fg=FG_TEXT).pack(side=tk.LEFT)

tk.Label(title_bar, text="HOST", font=("Arial", 10, "bold"),
         bg=ACCENT, fg="white", padx=8, pady=2).pack(side=tk.LEFT, padx=(10, 0))

# --- Toolbar ---
toolbar = tk.Frame(root, bg=BG_MEDIUM, pady=8, padx=15)
toolbar.pack(side=tk.TOP, fill=tk.X)

tk.Label(toolbar, text="Brush:", bg=BG_MEDIUM, fg=FG_DIM,
         font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 8))

color_buttons = []
for color in COLORS:
    btn = tk.Button(toolbar, bg=color, activebackground=color, width=2, height=1,
                    relief=tk.FLAT, bd=0,
                    highlightbackground=ACCENT if color == current_color else BG_MEDIUM,
                    highlightthickness=3 if color == current_color else 1,
                    command=lambda c=color: pick_color(c))
    btn.pack(side=tk.LEFT, padx=2)
    color_buttons.append((btn, color))

tk.Frame(toolbar, width=2, height=24, bg=BORDER_COLOR).pack(side=tk.LEFT, padx=12)

tk.Label(toolbar, text="Size:", bg=BG_MEDIUM, fg=FG_DIM,
         font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 5))

size_slider = tk.Scale(toolbar, from_=1, to=20, orient=tk.HORIZONTAL, length=120,
                       bg=BG_MEDIUM, fg=FG_TEXT, troughcolor=BG_LIGHT,
                       highlightthickness=0, bd=0, activebackground=ACCENT,
                       command=lambda val: set_brush_size(val))
size_slider.set(brush_size)
size_slider.pack(side=tk.LEFT)

def set_brush_size(val):
    global brush_size
    brush_size = int(float(val))

clear_btn = tk.Button(toolbar, text="Clear All", bg=DANGER, fg="white",
                      font=("Arial", 10, "bold"), relief=tk.FLAT,
                      activebackground="#ff6b7a", activeforeground="white",
                      command=clear_canvas, padx=12, pady=2, cursor="hand2")
clear_btn.pack(side=tk.RIGHT, padx=5)

# --- Main area ---
main_frame = tk.Frame(root, bg=BG_DARK)
main_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(4, 8))

# Canvas with border
canvas_border = tk.Frame(main_frame, bg=BORDER_COLOR, padx=2, pady=2)
canvas_border.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))

canvas = tk.Canvas(canvas_border, bg=CANVAS_BG, cursor="crosshair",
                   highlightthickness=0)
canvas.pack(fill=tk.BOTH, expand=True)

canvas.bind("<Button-1>", on_mouse_press)
canvas.bind("<B1-Motion>", on_mouse_drag)
canvas.bind("<ButtonRelease-1>", on_mouse_release)
canvas.bind("<Motion>", on_mouse_move)

# Chat sidebar
chat_frame = tk.Frame(main_frame, width=260, bg=BG_MEDIUM)
chat_frame.pack(side=tk.RIGHT, fill=tk.Y)
chat_frame.pack_propagate(False)

chat_header = tk.Frame(chat_frame, bg=BG_MEDIUM, pady=8)
chat_header.pack(fill=tk.X, padx=12)
tk.Label(chat_header, text="Chat", font=("Arial", 13, "bold"),
         bg=BG_MEDIUM, fg=FG_TEXT).pack(side=tk.LEFT)

tk.Frame(chat_frame, height=1, bg=BORDER_COLOR).pack(fill=tk.X, padx=12)

chat_log = tk.Text(chat_frame, state=tk.DISABLED, wrap=tk.WORD,
                    font=("Arial", 10), bg=CHAT_BG, fg=FG_TEXT,
                    highlightthickness=0, bd=0, padx=10, pady=8,
                    insertbackground=FG_TEXT, selectbackground=ACCENT)
chat_log.tag_config("name", foreground=ACCENT, font=("Arial", 10, "bold"))
chat_log.tag_config("message", foreground=FG_TEXT)
chat_log.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

chat_input_frame = tk.Frame(chat_frame, bg=BG_MEDIUM)
chat_input_frame.pack(fill=tk.X, padx=8, pady=(0, 10))

chat_entry = tk.Entry(chat_input_frame, font=("Arial", 10),
                      bg=BG_ENTRY, fg=FG_TEXT, insertbackground=FG_TEXT,
                      relief=tk.FLAT, highlightthickness=1,
                      highlightcolor=ACCENT, highlightbackground=BORDER_COLOR)
chat_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 6))
chat_entry.bind("<Return>", send_chat)

send_btn = tk.Button(chat_input_frame, text="Send", command=send_chat,
                     bg=ACCENT, fg="white", font=("Arial", 10, "bold"),
                     relief=tk.FLAT, activebackground=ACCENT_HOVER,
                     activeforeground="white", padx=14, pady=4, cursor="hand2")
send_btn.pack(side=tk.RIGHT)

# --- Status bar ---
status_bar = tk.Frame(root, bg=BG_LIGHT, pady=5, padx=15)
status_bar.pack(side=tk.BOTTOM, fill=tk.X)

my_ip = get_local_ip()

tk.Label(status_bar, text="●", fg="#4dff91", bg=BG_LIGHT,
         font=("Arial", 10)).pack(side=tk.LEFT)
status = tk.Label(status_bar, bg=BG_LIGHT, fg=FG_DIM, font=("Arial", 9),
                  text=f"  Hosting on {my_ip}:{PORT}  |  Peer command: python client.py {my_ip}")
status.pack(side=tk.LEFT)

# ============================================================
# START
# ============================================================
server_thread = threading.Thread(target=start_server, daemon=True)
server_thread.start()

root.geometry("1100x650")
root.minsize(800, 500)
root.mainloop()
