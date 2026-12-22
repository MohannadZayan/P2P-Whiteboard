import socket
import threading
import json
import sys
import tkinter as tk

# ============================================================
# CONFIGURATION
# ============================================================
# The server's IP address — passed as a command-line argument
# Usage: python client.py 192.168.1.10
if len(sys.argv) < 2:
    print("Usage: python client.py <server_ip>")
    print("Example: python client.py 192.168.1.10")
    sys.exit(1)

SERVER_IP = sys.argv[1]
SERVER_PORT = 5555

# ============================================================
# NETWORKING
# ============================================================
client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client_socket.connect((SERVER_IP, SERVER_PORT))
print(f"[*] Connected to server at {SERVER_IP}:{SERVER_PORT}")

def send_message(message):
    """Send a JSON message to the server."""
    try:
        data = json.dumps(message).encode("utf-8") + b"\n"
        client_socket.sendall(data)
    except:
        pass

def receive_messages():
    """Runs in a background thread — listens for messages from the server."""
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
    except:
        pass
    print("[!] Disconnected from server.")

# ============================================================
# GUI — Drawing, Chat, and Cursor Tracking
# ============================================================
prev_x = None
prev_y = None
current_color = "#000000"
brush_size = 3

COLORS = ["#000000", "#ff0000", "#0000ff", "#00aa00", "#ff8800", "#aa00ff", "#ffffff"]

def on_mouse_press(event):
    global prev_x, prev_y
    prev_x, prev_y = event.x, event.y

def on_mouse_drag(event):
    global prev_x, prev_y
    if prev_x is None:
        return
    x, y = event.x, event.y
    canvas.create_line(prev_x, prev_y, x, y, fill=current_color, width=brush_size, capstyle=tk.ROUND)

    message = {"type": "draw", "x1": prev_x, "y1": prev_y, "x2": x, "y2": y, "color": current_color, "width": brush_size}
    send_message(message)

    prev_x, prev_y = x, y

def on_mouse_release(event):
    global prev_x, prev_y
    prev_x, prev_y = None, None

def on_mouse_move(event):
    message = {"type": "cursor", "x": event.x, "y": event.y, "name": "Client"}
    send_message(message)

def draw_on_canvas(msg):
    canvas.create_line(msg["x1"], msg["y1"], msg["x2"], msg["y2"],
                       fill=msg["color"], width=msg["width"], capstyle=tk.ROUND)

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
    remote_cursor_id = canvas.create_oval(x - r, y - r, x + r, y + r, fill="#ff4444", outline="#cc0000", width=2)
    remote_cursor_label_id = canvas.create_text(x + 12, y - 12, text=msg.get("name", "Peer"),
                                                 fill="#ff4444", font=("Arial", 9, "bold"), anchor="w")

def pick_color(color):
    global current_color
    current_color = color
    for btn, c in color_buttons:
        btn.config(relief=tk.SUNKEN if c == current_color else tk.RAISED)

def clear_canvas():
    canvas.delete("all")
    message = {"type": "clear"}
    send_message(message)

def handle_clear():
    canvas.delete("all")

def send_chat(event=None):
    text = chat_entry.get().strip()
    if not text:
        return
    chat_entry.delete(0, tk.END)
    show_chat_message({"name": "You", "text": text})
    message = {"type": "chat", "name": "Client", "text": text}
    send_message(message)

def show_chat_message(msg):
    chat_log.config(state=tk.NORMAL)
    chat_log.insert(tk.END, f"{msg['name']}: {msg['text']}\n")
    chat_log.see(tk.END)
    chat_log.config(state=tk.DISABLED)

# ============================================================
# BUILD THE WINDOW
# ============================================================
root = tk.Tk()
root.title("P2P Whiteboard - Client")
root.configure(bg="#f0f0f0")

# --- Top toolbar ---
toolbar = tk.Frame(root, bg="#e0e0e0", pady=5, padx=10)
toolbar.pack(side=tk.TOP, fill=tk.X)

tk.Label(toolbar, text="Colors:", bg="#e0e0e0", font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 5))

color_buttons = []
for color in COLORS:
    btn = tk.Button(toolbar, bg=color, width=3, height=1,
                    relief=tk.SUNKEN if color == current_color else tk.RAISED,
                    command=lambda c=color: pick_color(c))
    btn.pack(side=tk.LEFT, padx=1)
    color_buttons.append((btn, color))

tk.Label(toolbar, text="  Size:", bg="#e0e0e0", font=("Arial", 10)).pack(side=tk.LEFT, padx=(10, 5))

def on_size_change(val):
    global brush_size
    brush_size = int(float(val))

size_slider = tk.Scale(toolbar, from_=1, to=20, orient=tk.HORIZONTAL, length=120,
                       bg="#e0e0e0", highlightthickness=0, command=on_size_change)
size_slider.set(brush_size)
size_slider.pack(side=tk.LEFT)

clear_btn = tk.Button(toolbar, text="Clear All", bg="#ff6666", fg="white",
                      font=("Arial", 10, "bold"), command=clear_canvas, padx=10)
clear_btn.pack(side=tk.RIGHT, padx=5)

# --- Main area: Canvas + Chat ---
main_frame = tk.Frame(root)
main_frame.pack(fill=tk.BOTH, expand=True)

# Canvas
canvas = tk.Canvas(main_frame, bg="white", cursor="crosshair")
canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

canvas.bind("<Button-1>", on_mouse_press)
canvas.bind("<B1-Motion>", on_mouse_drag)
canvas.bind("<ButtonRelease-1>", on_mouse_release)
canvas.bind("<Motion>", on_mouse_move)

# Chat sidebar
chat_frame = tk.Frame(main_frame, width=250, bg="#f5f5f5")
chat_frame.pack(side=tk.RIGHT, fill=tk.Y)
chat_frame.pack_propagate(False)

tk.Label(chat_frame, text="Chat", font=("Arial", 12, "bold"), bg="#f5f5f5").pack(pady=5)

chat_log = tk.Text(chat_frame, state=tk.DISABLED, wrap=tk.WORD, font=("Arial", 10),
                    bg="white", height=20)
chat_log.pack(fill=tk.BOTH, expand=True, padx=5, pady=(0, 5))

chat_entry = tk.Entry(chat_frame, font=("Arial", 10))
chat_entry.pack(fill=tk.X, padx=5, pady=(0, 5))
chat_entry.bind("<Return>", send_chat)

send_btn = tk.Button(chat_frame, text="Send", command=send_chat, bg="#4488ff", fg="white",
                     font=("Arial", 10, "bold"))
send_btn.pack(fill=tk.X, padx=5, pady=(0, 5))

# --- Status bar ---
status = tk.Label(root, text=f"Connected to {SERVER_IP}:{SERVER_PORT}", bg="#333333", fg="white",
                  anchor="w", padx=10, font=("Arial", 9))
status.pack(side=tk.BOTTOM, fill=tk.X)

# ============================================================
# START EVERYTHING
# ============================================================
recv_thread = threading.Thread(target=receive_messages, daemon=True)
recv_thread.start()

root.geometry("1000x600")
root.mainloop()
client_socket.close()
