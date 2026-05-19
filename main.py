"""
Clipboard History - Track and search clipboard history with persistence.
"""

import os
import sys
import time
import json
import threading
from datetime import datetime

try:
    import pyperclip
except ImportError:
    print("Install pyperclip: pip install pyperclip")
    sys.exit(1)

from colorama import Fore, Style, init
init()

# ─────────────────────────────────────────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────────────────────────────────────────
HISTORY_FILE = "clipboard_history.json"
MAX_HISTORY = 500
POLL_INTERVAL = 0.5

# ─────────────────────────────────────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def get_timestamp() -> str:
    return datetime.now().strftime("%H:%M:%S")

def log(log_type: str, message: str):
    timestamp = get_timestamp()
    if log_type == "COP":
        tag = f"{Fore.GREEN}COP{Style.RESET_ALL}"
    elif log_type == "DBG":
        tag = f"{Fore.RED}DBG{Style.RESET_ALL}"
    elif log_type == "WAR":
        tag = f"{Fore.YELLOW}WAR{Style.RESET_ALL}"
    elif log_type == "INF":
        tag = f"{Fore.BLUE}INF{Style.RESET_ALL}"
    elif log_type == "SYS":
        tag = f"{Fore.MAGENTA}SYS{Style.RESET_ALL}"
    else:
        tag = f"{Fore.WHITE}{log_type}{Style.RESET_ALL}"
    print(f"{Fore.WHITE}{timestamp}{Style.RESET_ALL}  {tag}  {Fore.WHITE}{message}{Style.RESET_ALL}")

def load_history() -> list:
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def save_history(history: list):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-MAX_HISTORY:], f, indent=2, ensure_ascii=False)

# ─────────────────────────────────────────────────────────────────────────────
#  MONITOR
# ─────────────────────────────────────────────────────────────────────────────
def monitor_clipboard(history: list, lock: threading.Lock, stop_event: threading.Event):
    last_content = ""
    try:
        last_content = pyperclip.paste()
    except Exception:
        pass

    while not stop_event.is_set():
        try:
            current = pyperclip.paste()
            if current and current != last_content:
                last_content = current
                entry = {
                    "content": current[:1000],
                    "date": datetime.now().isoformat(),
                    "length": len(current)
                }
                with lock:
                    history.append(entry)
                    if len(history) > MAX_HISTORY:
                        history.pop(0)
                    save_history(history)

                preview = current[:50].replace("\n", " ")
                log("COP", f"Captured | {preview}{'...' if len(current) > 50 else ''}")

        except Exception:
            pass

        time.sleep(POLL_INTERVAL)

# ─────────────────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main():
    if os.name == "nt":
        os.system("")

    os.system('cls' if os.name == 'nt' else 'clear')
    print("")

    log("SYS", "Clipboard History")
    print("")

    # Mode
    print(f"{Fore.LIGHTBLACK_EX}  Modes:{Style.RESET_ALL}")
    print(f"{Fore.WHITE}  1 - Start monitoring{Style.RESET_ALL}")
    print(f"{Fore.WHITE}  2 - View history{Style.RESET_ALL}")
    print(f"{Fore.WHITE}  3 - Search history{Style.RESET_ALL}")
    print(f"{Fore.WHITE}  4 - Copy from history (by index){Style.RESET_ALL}")
    print(f"{Fore.WHITE}  5 - Clear history{Style.RESET_ALL}")
    print("")

    mode = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Select mode: ").strip()

    if mode == "1":
        history = load_history()
        lock = threading.Lock()
        stop_event = threading.Event()

        log("INF", f"Loaded {len(history)} previous entries")
        log("INF", f"Monitoring clipboard | poll {POLL_INTERVAL}s")
        log("INF", "Press Ctrl+C to stop")
        print("")

        monitor_thread = threading.Thread(target=monitor_clipboard, args=(history, lock, stop_event), daemon=True)
        monitor_thread.start()

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            stop_event.set()
            save_history(history)
            print("")
            log("INF", f"Saved {len(history)} entries")
            log("WAR", "Stopped")

    elif mode == "2":
        history = load_history()
        if not history:
            log("INF", "No history")
            return

        try:
            count_input = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Show last N entries (Default: 20): ").strip()
            count = int(count_input) if count_input else 20
        except ValueError:
            count = 20

        print("")
        for i, entry in enumerate(history[-count:]):
            idx = len(history) - count + i
            preview = entry["content"][:60].replace("\n", " ")
            date = entry["date"][11:19]
            print(f"  {Fore.LIGHTBLACK_EX}[{idx}]{Style.RESET_ALL} {Fore.WHITE}{date}{Style.RESET_ALL} | {preview}{'...' if len(entry['content']) > 60 else ''}")

        print("")
        log("INF", f"Total entries | {len(history)}")

    elif mode == "3":
        history = load_history()
        query = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Search: ").strip().lower()
        if not query:
            return

        results = [(i, e) for i, e in enumerate(history) if query in e["content"].lower()]
        print("")
        if results:
            log("COP", f"Found {len(results)} matches")
            print("")
            for idx, entry in results[-20:]:
                preview = entry["content"][:60].replace("\n", " ")
                print(f"  {Fore.LIGHTBLACK_EX}[{idx}]{Style.RESET_ALL} {preview}")
        else:
            log("INF", "No matches")

    elif mode == "4":
        history = load_history()
        try:
            idx_input = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Index to copy: ").strip()
            idx = int(idx_input)
            if 0 <= idx < len(history):
                pyperclip.copy(history[idx]["content"])
                log("COP", "Copied to clipboard")
            else:
                log("DBG", "Invalid index")
        except ValueError:
            log("DBG", "Invalid input")

    elif mode == "5":
        confirm = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Clear all history? (y/n): ").strip().lower()
        if confirm == "y":
            save_history([])
            log("COP", "History cleared")

    else:
        log("DBG", "Invalid mode")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("")
        log("WAR", "Interrupted")
