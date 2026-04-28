import http.server
import socketserver
import json
import os
import psutil
import time
import requests
from urllib.parse import urlparse, parse_qs
import uuid
from config.settings import DASHBOARD_PASSWORD, MONGO_URI

# In-memory session store
SESSIONS = set()

# MongoDB Connection
db = None
if MONGO_URI:
    try:
        from pymongo import MongoClient
        client = MongoClient(MONGO_URI)
        db = client.get_database("smartflow")
        print("Connected to MongoDB for user authentication.")
    except Exception as e:
        print(f"Failed to connect to MongoDB: {e}")

PORT = 8000
LOG_FILE = "logs/recent.log"
STATUS_FILE = "data/agent_status.json"
OLLAMA_URL = "http://localhost:11434"

# Context window limits per model family
MODEL_CONTEXT_LIMITS = {
    "qwen": 32768,
    "llama3.2:1b": 8192,
    "llama3.2:3b": 8192,
    "llama3": 8192,
    "mistral": 8192,
    "gemma": 8192,
    "phi": 4096,
    "nomic": 2048,
    "default": 4096
}

def get_context_limit(model_name):
    """Get context window limit for a model."""
    name = model_name.lower()
    for key, limit in MODEL_CONTEXT_LIMITS.items():
        if key in name:
            return limit
    return MODEL_CONTEXT_LIMITS["default"]


class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        # Silence HTTP access logs
        return 

    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        if path.startswith("/api/"):
            if path == "/api/status":
                if not self.check_auth(): return
                self.handle_status_api()
            elif path == "/api/models":
                if not self.check_auth(): return
                self.handle_list_models()
            elif path == "/api/session_details":
                if not self.check_auth(): return
                self.handle_session_details()
            elif path == "/api/chats":
                if not self.check_auth(): return
                self.handle_list_chats()
            elif path == "/api/chat":
                if not self.check_auth(): return
                self.handle_get_chat()
            elif path == "/api/download":
                if not self.check_auth(): return
                self.handle_download()
            elif path == "/api/web_history":
                if not self.check_auth(): return
                self.handle_web_history()
            else:
                self._json_response({"error": "API route not found"}, code=404)
        else:
            # Not an API route and we are not serving static files anymore
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><body style='background:#0a0a0f;color:#818cf8;font-family:sans-serif;display:flex;justify-content:center;align-items:center;height:100vh;'><div><h1>Relay API Node Online</h1><p>Connect using Next.js Dashboard on port 3000</p></div></body></html>")

    def do_POST(self):
        parsed_path = urlparse(self.path)
        if parsed_path.path == "/api/login":
            self.handle_login()
        elif parsed_path.path == "/api/control":
            if not self.check_auth(): return
            self.handle_control_api()
        elif parsed_path.path == "/api/command":
            if not self.check_auth(): return
            self.handle_command_api()
        elif parsed_path.path == "/api/models":
            if not self.check_auth(): return
            self.handle_set_model()
        elif parsed_path.path == "/api/chat":
            if not self.check_auth(): return
            self.handle_send_chat()
        elif parsed_path.path == "/api/chat/new":
            if not self.check_auth(): return
            self.handle_new_chat()
        elif parsed_path.path == "/api/chat/delete":
            if not self.check_auth(): return
            self.handle_delete_chat()

    # ─── Auth Logic ────────────────────────────────
    def check_auth(self):
        """Check for session cookie or header."""
        auth_header = self.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            if token in SESSIONS:
                return True
        
        # Check cookies
        cookie = self.headers.get('Cookie', '')
        if 'session_id=' in cookie:
            token = cookie.split('session_id=')[1].split(';')[0]
            if token in SESSIONS:
                return True

        self._json_response({"error": "Unauthorized"}, code=401)
        return False

    def handle_login(self):
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data)
            password = data.get("password", "")
            username = data.get("username", "admin") # Default to admin for now

            is_valid = False
            user_data = None

            # 1. Try MongoDB if available
            if db is not None:
                user = db.users.find_one({"username": username, "password": password})
                if user:
                    is_valid = True
                    user_data = {"username": user["username"], "role": user.get("role", "admin")}
            
            # 2. Fallback to settings password for admin
            if not is_valid and username == "admin" and password == DASHBOARD_PASSWORD:
                is_valid = True
                user_data = {"username": "admin", "role": "root"}

            if is_valid:
                session_id = str(uuid.uuid4())
                SESSIONS.add(session_id)
                self._json_response({
                    "status": "ok",
                    "session_id": session_id,
                    "user": user_data,
                    "message": "Login successful"
                })
            else:
                self._json_response({"error": "Invalid credentials"}, code=401)
        except Exception as e:
            self._json_response({"error": str(e)}, code=400)

    # ─── Command API ──────────────────────────────
    def handle_command_api(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data)
        command = data.get("command", "").strip()

        WEB_CHAT_ID = 88888888

        print(f"[WEB] Command: {command}")

        def process_web_cmd(cmd, cid):
            from core.bot_router import route_command
            from core.logger import log
            from core.memory import save_message, load_chat_history
            from services.llm_service import ask_llm
            from services.telegram_service import send_telegram_message

            log(f"📩 [WebUI]: {cmd}")

            if route_command(cmd, cid):
                return

            # Fallback to standard LLM chat
            try:
                save_message(cid, "user", cmd)
                history = load_chat_history(cid, limit=25)
                response = ask_llm(history)
                save_message(cid, "assistant", response)
                log(f"🧠 [AI]: {response[:200]}")
            except Exception as e:
                log(f"❌ LLM Error: {e}")

        import threading
        threading.Thread(target=process_web_cmd, args=(command, WEB_CHAT_ID), daemon=True).start()

        self._json_response({"status": "ok", "message": f"Command received: {command}"})

    # ─── Status API ───────────────────────────────
    def handle_status_api(self):
        from agents.system_monitor import quick_status
        health = quick_status()
        
        cpu = health.get("cpu", 0)
        ram = health.get("memory_percent", 0)
        score = health.get("score", 100)
        tier = health.get("tier", "optimal")

        agents = {"Orchestrator": "Idle", "Researcher": "Idle", "Developer": "Idle", "Critic": "Idle"}
        state = "Standby"
        mission_state = "INIT"
        web_search_count = 0
        sessions = 0
        active_model = "llama3.2:3b"

        current_session_id = None
        if os.path.exists(STATUS_FILE):
            try:
                with open(STATUS_FILE, "r") as f:
                    data = json.load(f)
                    agents.update(data.get("agents", {}))
                    state = data.get("state", "Standby")
                    mission_state = data.get("mission_state", "INIT")
                    web_search_count = data.get("web_search_count", 0)
                    current_session_id = data.get("session_id")
            except: pass

        session_list = []
        if os.path.exists("logs/sessions"):
            files = sorted(os.listdir("logs/sessions"), reverse=True)
            sessions = len(files)
            for f in files[:10]: # Return last 10 sessions
                session_list.append({
                    "id": f.replace("session_", "").replace(".json", ""),
                    "file": f,
                    "is_active": current_session_id in f if current_session_id else False
                })

        # Get active model from settings file
        if os.path.exists("data/model_config.json"):
            try:
                with open("data/model_config.json", "r") as f:
                    active_model = json.load(f).get("active_model", active_model)
            except: pass

        # Recent Logs — show last 50 lines with multi-line support
        recent_logs = []
        if os.path.exists(LOG_FILE):
            try:
                with open(LOG_FILE, "r", encoding="utf-8") as f:
                    lines = f.readlines()[-50:]
                    for line in lines:
                        line = line.strip()
                        if not line:
                            continue
                        
                        # New log entry detected by [timestamp]
                        if line.startswith("[") and "]" in line:
                            parts = line.split("]", 1)
                            timestamp = parts[0].replace("[", "").strip()
                            time_part = timestamp.split(" ")[1] if " " in timestamp else timestamp
                            content = parts[1].strip()
                            sender = "System"
                            
                            # Detect sender
                            if "📩 [" in content:
                                try:
                                    sender = content.split("[", 1)[1].split("]", 1)[0]
                                    content = content.split("]: ", 1)[1] if "]: " in content else content
                                except: pass
                            elif any(e in content for e in ["🧠", "🤖"]):
                                sender = "AI"
                            elif "❌" in content:
                                sender = "Error"
                                
                            recent_logs.append({
                                "time": time_part[:8],
                                "sender": sender,
                                "content": content
                            })
                        elif recent_logs:
                            # Append to previous entry if it's a continuation line (multi-line log)
                            recent_logs[-1]["content"] += "\n" + line
            except: pass

        # Get RAG Stats
        rag_stats = {"total_chunks": 0}
        try:
            from agents.rag_engine import get_index_stats
            rag_stats = get_index_stats()
        except: pass

        # Latest Analysis Report
        analysis_report = "No active session reports."
        if os.path.exists("logs/sessions"):
            session_files = sorted([f for f in os.listdir("logs/sessions") if f.endswith(".json")], reverse=True)
            if session_files:
                try:
                    with open(os.path.join("logs/sessions", session_files[0]), "r") as f:
                        session_data = json.load(f)
                        if session_data:
                            agent_msgs = [m for m in session_data if m.get("sender") != "User"][-3:]
                            if agent_msgs:
                                analysis_report = "\n\n".join(
                                    [f"[{m['sender']}]: {m['content'][:500]}" for m in agent_msgs]
                                )
                except: pass

        response_data = {
            "metrics": {"cpu": cpu, "ram": ram, "sessions": sessions, "score": score, "tier": tier, "rag": rag_stats},
            "agents": agents,
            "state": state,
            "mission_state": mission_state,
            "web_search_count": web_search_count,
            "current_session": current_session_id,
            "session_history": session_list,
            "logs": recent_logs,
            "analysis": analysis_report,
            "active_model": active_model
        }

        self._json_response(response_data)

    # ─── Model List API ───────────────────────────
    def handle_list_models(self):
        """GET /api/models — list all Ollama models with context limits."""
        models = []
        try:
            resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
            if resp.status_code == 200:
                for m in resp.json().get("models", []):
                    name = m.get("name", "unknown")
                    size_mb = round(m.get("size", 0) / 1e6, 1)
                    models.append({
                        "name": name,
                        "size_mb": size_mb,
                        "context_limit": get_context_limit(name)
                    })
        except Exception as e:
            print(f"Error fetching models: {e}")

        # Include the currently active model
        active_model = "llama3.2:3b"
        if os.path.exists("data/model_config.json"):
            try:
                with open("data/model_config.json", "r") as f:
                    active_model = json.load(f).get("active_model", active_model)
            except: pass

        self._json_response({"models": models, "active_model": active_model})

    # ─── Model Set API ────────────────────────────
    def handle_set_model(self):
        """POST /api/models — switch the active model."""
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data)
        new_model = data.get("model")

        if not new_model:
            self._json_response({"status": "error", "message": "No model specified"}, code=400)
            return

        # Persist model choice
        os.makedirs("data", exist_ok=True)
        with open("data/model_config.json", "w") as f:
            json.dump({"active_model": new_model, "context_limit": get_context_limit(new_model)}, f)

        # Also update the in-memory model in llm_service
        try:
            import services.llm_service as llm
            llm.ANALYSIS_MODEL = new_model
            from core.logger import log
            log(f"🔄 Active model changed to: {new_model}")
        except: pass

        print(f"[WEB] Model switched to: {new_model}")
        self._json_response({"status": "ok", "message": f"Model set to {new_model}", "context_limit": get_context_limit(new_model)})

    # ─── Session Details API ──────────────────────
    def handle_session_details(self):
        """GET /api/session_details?id=... — fetch full session log."""
        query = parse_qs(urlparse(self.path).query)
        session_id = query.get("id", [None])[0]
        
        if not session_id:
            self._json_response({"status": "error", "message": "No session ID"}, code=400)
            return

        file_path = os.path.join("logs/sessions", f"session_{session_id}.json")
        if os.path.exists(file_path):
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._json_response(data)
            except Exception as e:
                self._json_response({"status": "error", "message": str(e)}, code=500)
        else:
            self._json_response({"status": "error", "message": "Session not found"}, code=404)

    # ─── Control API ──────────────────────────────
    def handle_control_api(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data)
        action = data.get("action")
        target_sid = data.get("session_id")

        print(f"[WEB] Admin Action: {action} on {target_sid or 'active system'}")

        if action == "delete" and target_sid:
            file_path = os.path.join("logs/sessions", f"session_{target_sid}.json")
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                    self._json_response({"status": "ok", "message": f"Session {target_sid} deleted"})
                    return
                except Exception as e:
                    self._json_response({"status": "error", "message": str(e)}, code=500)
                    return
            else:
                self._json_response({"status": "error", "message": "File not found"}, code=404)
                return

        os.makedirs("data", exist_ok=True)
        # Include session_id in the control signal if provided
        control_data = {"action": action, "timestamp": time.time(), "session_id": target_sid}
        
        # If no target_sid, try to get the current one from status
        if not target_sid and os.path.exists(STATUS_FILE):
             try:
                 with open(STATUS_FILE, "r") as f:
                     control_data["session_id"] = json.load(f).get("session_id")
             except: pass

        with open(data_path := "data/admin_control.json", "w") as f:
            json.dump(control_data, f)

        self._json_response({"status": "ok", "message": f"Command '{action}' pending for {control_data.get('session_id', 'system')}"})

    # ─── Utility ──────────────────────────────────
    def _json_response(self, data, code=200):
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            # Client closed connection prematurely, common in polling/mobile
            pass
        except Exception as e:
            print(f"Server error during JSON response: {e}")

    # ─── Chat Management APIs ─────────────────────
    def handle_list_chats(self):
        """GET /api/chats — list all chat conversations."""
        import glob
        chats = []
        data_dir = os.path.join(os.getcwd(), "data")
        
        # Find all chat JSON files (user ID based)
        for filepath in glob.glob(os.path.join(data_dir, "*.json")):
            fname = os.path.basename(filepath)
            # Skip non-chat files
            skip_names = ["llm_cache", "embed_cache", "admin_control", "agent_status", 
                         "metrics", "performance", "proposals", "test_chat", "model_config",
                         "search_history", "search_summaries"]
            if any(fname.startswith(s) for s in skip_names):
                continue
            
            # Must be a numeric ID or date-based chat file
            chat_id = fname.replace(".json", "")
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                if not isinstance(data, dict):
                    continue
                
                # Get most recent messages for preview
                all_msgs = []
                for date_key in sorted(data.keys(), reverse=True):
                    msgs = data.get(date_key, [])
                    if isinstance(msgs, list):
                        all_msgs.extend(msgs)
                
                if not all_msgs:
                    continue
                
                # Get last message for preview
                last_msg = all_msgs[-1] if all_msgs else {}
                preview = last_msg.get("content", "")[:80]
                
                # Determine title from first user message
                first_user = next((m for m in all_msgs if m.get("role") == "user"), None)
                title = first_user.get("content", "New Chat")[:50] if first_user else "New Chat"
                
                # Get modification time
                mtime = os.path.getmtime(filepath)
                
                chats.append({
                    "id": chat_id,
                    "title": title,
                    "preview": preview,
                    "message_count": len(all_msgs),
                    "last_modified": time.strftime("%Y-%m-%d %H:%M", time.localtime(mtime)),
                    "timestamp": mtime
                })
            except:
                continue
        
        # Sort by most recent first
        chats.sort(key=lambda x: x.get("timestamp", 0), reverse=True)
        self._json_response({"chats": chats})

    def handle_get_chat(self):
        """GET /api/chat?id=<chat_id> — get full chat history."""
        query = parse_qs(urlparse(self.path).query)
        chat_id = query.get("id", [None])[0]
        
        if not chat_id:
            self._json_response({"error": "No chat ID provided"}, code=400)
            return
        
        from core.memory import load_chat_history
        messages = load_chat_history(chat_id, limit=100)
        self._json_response({"id": chat_id, "messages": messages})

    def handle_send_chat(self):
        """POST /api/chat — send a message and get AI response."""
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data)
        
        chat_id = data.get("chat_id", "88888888")
        message = data.get("message", "").strip()
        
        if not message:
            self._json_response({"error": "Empty message"}, code=400)
            return
        
        # Acknowledge immediately 
        self._json_response({"status": "processing", "chat_id": chat_id})
        
        # Process in background
        def _process(cid, msg):
            from core.bot_router import route_command
            from core.logger import log
            from core.memory import save_message, load_chat_history
            from services.llm_service import ask_llm
            
            log(f"📩 [WebUI Chat {cid}]: {msg}")
            save_message(cid, "user", msg)
            
            if route_command(msg, cid):
                return
            
            try:
                history = load_chat_history(cid, limit=25)
                sys_msg = {"role": "system", "content": "You are the Relay v5.0 Pro AI Interface. Be proactive, professional, and detailed. You are running on Windows. Provide code solutions in Markdown blocks."}
                response = ask_llm([sys_msg] + history)
                save_message(cid, "assistant", response)
                log(f"🧠 [AI → Chat {cid}]: {response[:200]}")
            except Exception as e:
                log(f"❌ Chat LLM Error: {e}")
                save_message(cid, "assistant", f"⚠️ AI temporarily unavailable: {e}")
        
        import threading
        threading.Thread(target=_process, args=(chat_id, message), daemon=True).start()

    def handle_new_chat(self):
        """POST /api/chat/new — create a new chat conversation."""
        # Generate a unique ID based on timestamp
        new_id = str(int(time.time() * 1000))[-10:]
        
        # Create the chat file with empty structure
        filepath = os.path.join(os.getcwd(), "data", f"{new_id}.json")
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        from datetime import datetime
        today = datetime.now().strftime("%Y-%m-%d")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({today: []}, f)
        
        self._json_response({"status": "ok", "chat_id": new_id})

    def handle_delete_chat(self):
        """POST /api/chat/delete — delete a chat conversation."""
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data)
        chat_id = data.get("chat_id")
        
        if not chat_id:
            self._json_response({"error": "No chat ID"}, code=400)
            return
        
        filepath = os.path.join(os.getcwd(), "data", f"{chat_id}.json")
        if os.path.exists(filepath):
            os.remove(filepath)
            self._json_response({"status": "ok", "message": f"Chat {chat_id} deleted"})
        else:
            self._json_response({"error": "Chat not found"}, code=404)

    def handle_web_history(self):
        """GET /api/web_history — get web search history."""
        try:
            from tools.web_tools import get_search_history
            history = get_search_history(limit=20)
            self._json_response({"history": history})
        except Exception as e:
            self._json_response({"error": str(e)}, code=500)

    def handle_download(self):
        """GET /api/download?file=<path> — download a file."""
        query = parse_qs(urlparse(self.path).query)
        file_path = query.get("file", [None])[0]
        
        if not file_path:
            self._json_response({"error": "No file path provided"}, code=400)
            return

        # Security check: Only allow files from specific directories
        # Normalize paths for Windows
        abs_path = os.path.abspath(file_path)
        base_dir = os.path.abspath(os.getcwd())
        
        allowed_paths = [
            os.path.join(base_dir, "reports"),
            os.path.join(base_dir, "data"),
            os.path.join(base_dir, "tmp"),
            os.path.join(base_dir, "logs")
        ]
        
        is_allowed = any(abs_path.startswith(os.path.abspath(p)) for p in allowed_paths)
        
        if not is_allowed or not os.path.exists(abs_path) or os.path.isdir(abs_path):
            self._json_response({"error": "File not found or access denied"}, code=404)
            return

        try:
            filename = os.path.basename(abs_path)
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(os.path.getsize(abs_path)))
            self.end_headers()
            with open(abs_path, "rb") as f:
                self.wfile.write(f.read())
        except Exception as e:
            # We can't send JSON here if headers were already sent, but TCPServer handles this
            print(f"❌ Download error: {e}")


# Run Server
def start_dashboard():
    """Starts the dashboard server in a blocking way (intended for threads)."""
    socketserver.TCPServer.allow_reuse_address = True
    try:
        with socketserver.TCPServer(("", PORT), DashboardHandler) as httpd:
            print(f"🚀 Dashboard running at http://localhost:{PORT}")
            httpd.serve_forever()
    except Exception as e:
        print(f"❌ Dashboard failed to start: {e}")

if __name__ == "__main__":
    start_dashboard()
