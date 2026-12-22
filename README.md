# P2P Whiteboard

A peer-to-peer shared whiteboard application built with Python sockets and tkinter.  
Draw on one computer and see it appear on another in real-time over the same WiFi network.

**Course:** CC431 Computer Networks  
**Built with:** Python (socket, threading, json, tkinter — all built-in, zero installs)

---

## Features

- **Shared Drawing Canvas** — draw with your mouse, strokes appear on all connected peers instantly
- **Live Chat** — text chat sidebar for messaging while drawing
- **Cursor Tracking** — see a colored dot showing where the other peer's mouse is
- **Color Picker** — 8 brush colors (white, pink, blue, green, orange, purple, magenta, gold)
- **Brush Size Slider** — adjustable stroke width from 1 to 20
- **Clear Canvas** — one button clears the board for everyone

---

## How to Run

### Prerequisites
- Python 3.x installed on both computers
- Both computers connected to the **same WiFi network**

### Step 1: Get Your IP Address

On the computer that will host (run the server):

**Linux:**
```bash
hostname -I
```

**Windows:**
```bash
ipconfig
```

Look for the IPv4 address (e.g., `192.168.1.10`).

### Step 2: Start the Server (Host)

On the host computer, open a terminal and run:

```bash
python3 server.py
```

The terminal will print something like:
```
[*] Server started on 192.168.1.10:5555
[*] Tell the other peer to run:  python client.py 192.168.1.10
```

### Step 3: Start the Client (Joiner)

On the second computer, open a terminal and run:

```bash
python3 client.py 192.168.1.10
```

Replace `192.168.1.10` with the actual IP from Step 1.

### Step 4: Draw!

Both windows are now synced. Draw on either one and it appears on both.

---

## Architecture

```
Host Computer (server.py)          Peer Computer (client.py)
┌──────────────────────┐           ┌──────────────────────┐
│  Whiteboard GUI      │◄──TCP───►│  Whiteboard GUI      │
│  + Listens on :5555  │  socket  │  + Connects to host  │
│  + Relays events     │          │                      │
└──────────────────────┘           └──────────────────────┘
```

- Uses **TCP sockets** (SOCK_STREAM) for reliable, ordered delivery
- Messages are **JSON-encoded**, one per line, terminated by `\n`
- The server relays every message it receives to all other connected peers
- **Threading** keeps the GUI responsive while network I/O happens in the background

### Message Format

Each event sent over the network is a JSON object:

| Type | Fields | Example |
|------|--------|---------|
| `draw` | x1, y1, x2, y2, color, width | `{"type":"draw","x1":100,"y1":50,"x2":105,"y2":55,"color":"#ff4d6a","width":3}` |
| `chat` | name, text | `{"type":"chat","name":"Server","text":"hello!"}` |
| `cursor` | x, y, name | `{"type":"cursor","x":300,"y":200,"name":"Client"}` |
| `clear` | *(none)* | `{"type":"clear"}` |

---

## Code Explanation

### server.py

#### Configuration & Utilities

| Function | What It Does |
|----------|-------------|
| `get_local_ip()` | Finds this computer's real LAN IP address (e.g., 192.168.1.10) by opening a dummy UDP socket. More reliable than `gethostname()` which sometimes returns 127.0.0.1. |

#### Networking Functions

| Function | What It Does |
|----------|-------------|
| `broadcast(message, sender_socket)` | Takes a message and sends it to every connected client except the one who originally sent it. This prevents echoing a message back to its sender. Encodes the message as JSON bytes with a newline delimiter. |
| `handle_client(client_socket, addr)` | Runs in its own thread, one per connected peer. Continuously receives data from that peer, parses JSON messages from the byte stream, draws/chats/shows cursor on the server's own canvas, and calls `broadcast()` to relay the message to all other peers. |
| `start_server()` | Creates the TCP server socket, binds it to port 5555 on all interfaces (`0.0.0.0`), and enters a loop calling `accept()` to wait for new connections. Each new connection spawns a `handle_client` thread. |
| `send_to_all_clients(message)` | Convenience wrapper — when the server itself draws or chats, this sends that event to every connected client. |

#### Drawing Functions

| Function | What It Does |
|----------|-------------|
| `on_mouse_press(event)` | Records the starting position when you click the mouse. |
| `on_mouse_drag(event)` | Called continuously as you drag the mouse. Draws a line segment from the previous position to the current position on the canvas, then sends the segment as a `draw` message over the network. |
| `on_mouse_release(event)` | Resets the previous position so the next click starts a fresh stroke. |
| `on_mouse_move(event)` | Sends the current mouse position as a `cursor` message so other peers can see where your mouse is. |
| `draw_on_canvas(msg)` | Receives a `draw` message from a remote peer and draws the line segment on the local canvas. |
| `show_remote_cursor(msg)` | Displays a colored dot and label showing where the other peer's cursor is. Deletes the previous dot before drawing the new one so it moves smoothly. |

#### UI Functions

| Function | What It Does |
|----------|-------------|
| `pick_color(color)` | Changes the current brush color and updates the toolbar to highlight the selected color button. |
| `clear_canvas()` | Deletes everything on the local canvas and sends a `clear` message to all peers so their canvases are cleared too. |
| `handle_clear()` | Receives a `clear` message from a remote peer and clears the local canvas. |
| `send_chat(event)` | Reads the text from the chat input box, displays it locally as "You:", and sends it as a `chat` message to all peers. |
| `show_chat_message(msg)` | Displays a chat message in the chat log with the sender's name in purple and the message text in white. |

---

### client.py

The client has the same drawing, chat, and cursor functions as the server. The only difference is in the networking:

#### Networking Functions

| Function | What It Does |
|----------|-------------|
| `send_message(message)` | Encodes a message as JSON bytes with a newline and sends it to the server. |
| `receive_messages()` | Runs in a background thread. Continuously receives data from the server, parses JSON messages, and calls the appropriate GUI function (draw, chat, cursor, or clear) for each one. |

The client does **not** have `broadcast()`, `handle_client()`, or `start_server()` because it only talks to the server — the server handles relaying messages to other peers.

---

## Network Concepts Used

- **TCP Sockets** — `socket(AF_INET, SOCK_STREAM)` creates a reliable, connection-oriented socket
- **`bind()`** — associates the server socket with an IP and port
- **`listen()`** — puts the server socket in a state where it waits for incoming connections
- **`accept()`** — blocks until a client connects, then returns a new socket dedicated to that client
- **`connect()`** — client-side call that initiates the TCP three-way handshake with the server
- **`sendall()`** — sends data over the TCP connection, guaranteeing all bytes are transmitted
- **`recv()`** — receives up to N bytes from the TCP connection
- **Threading** — allows the GUI and network listener to run simultaneously without blocking each other
- **JSON serialization** — converts Python dictionaries to byte strings for transmission over the socket
- **Message framing** — each JSON message is terminated with `\n` so the receiver knows where one message ends and the next begins (solving the buffer boundary problem from Lab 7)
