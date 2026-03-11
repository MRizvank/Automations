import threading
import queue
import time
import json
import os
import re
from core.logger import log
from services.llm_service import ask_llm
from memory.vector_store import store
from tools.workspace_tools import WORKSPACE_TOOLS, init_workspace

class MultiAgentSystem:
    def __init__(self, profiles_path="agents/profiles"):
        self.blackboard = queue.Queue()
        self.history = []
        self.summary = "" # Compressed context for long sessions
        self.agents = {}
        self.is_running = False
        self.profiles_path = profiles_path
        self.lock = threading.Lock() # For sequential LLM access
        self.session_id = time.strftime("%Y%m%d_%H%M%S")
        self.sessions_dir = "logs/sessions"
        self.agent_states = {} # Track individual agent status (Thinking, Idle, etc)
        self.mission_state = "INIT" # Phase 2: Global Finite State Machine
        self.web_search_count = 0  # 🛡️ Loop Prevention
        self.current_offset = {}
        self.telegram_callback = None # To send updates back to user
        if not os.path.exists(self.sessions_dir):
            os.makedirs(self.sessions_dir)

    def set_callback(self, callback):
        """Set a function to send real-time updates to Telegram."""
        self.telegram_callback = callback

    def register_agent(self, name):
        # Automatically load role prompt from markdown file if it exists
        profile_file = os.path.join(self.profiles_path, f"{name.lower()}.md")
        role_prompt = f"You are the {name}."
        
        if os.path.exists(profile_file):
            try:
                with open(profile_file, "r", encoding="utf-8") as f:
                    role_prompt = f.read()
                log(f"📖 Loaded profile for {name}")
            except Exception as e:
                log(f"Error loading profile for {name}: {e}")
        
        self.agents[name] = role_prompt
        self.agent_states[name] = "Idle"

    def post_message(self, sender, content):
        msg = {"sender": sender, "content": content, "timestamp": time.time(), "readable_time": time.ctime()}
        self.blackboard.put(msg)
        self.history.append(msg)
        log(f"📩 [{sender}]: {content[:100]}...")
        
        # Send update to Telegram if callback is set
        if self.telegram_callback and sender != "User":
            try:
                # Format: 🤖 Agent: Message snippet
                emoji = "🧠" if sender == "Researcher" else "💻" if sender == "Developer" else "🧐" if sender == "Critic" else "🎯"
                summary = content[:300] + ("..." if len(content) > 300 else "")
                self.telegram_callback(f"{emoji} *{sender}*:\n{summary}")
            except:
                pass
                
        self.save_session()

    def agent_loop(self, name):
        role_prompt = self.agents[name]
        log(f"🤖 Agent {name} started.")
        
        # Each thread keeps track of its own offset in the history
        self.current_offset[name] = 0
        
        while self.is_running:
            offset = self.current_offset.get(name, 0)
            if offset < len(self.history):
                msg = self.history[offset]
                self.current_offset[name] += 1
                
                if len(self.history) > 25 and not self.summary:
                    self.summarize_history()
                
                if len(self.history) > 50: # Hard brake even with summary
                    log("🛑 Safety Brake: MAS History extremely long. Stopping.")
                    self.stop()
                    break

                # Decision logic: Only talk if named
                content = msg["content"].lower()
                sender = msg["sender"]
                
                if "🏁" in content or "finished" in content:
                    log(f"🏁 Agent {name} sees end signal. Exiting.")
                    break
                
                if sender == name:
                    continue
                    
                should_respond = (name.lower() in content) or ("all:" in content)
                
                # Orchestrator should lead if User speaks and no one else is mentioned
                if sender == "User" and name == "Orchestrator":
                    agent_names = [a.lower() for a in self.agents.keys() if a != "Orchestrator"]
                    if not any(a in content for a in agent_names):
                        should_respond = True
                
                if should_respond:
                    # Throttle stampede locally
                    import random
                    time.sleep(random.uniform(0.1, 1.0))
                    
                    # Sequential access to LLM to prevent local timeouts
                    with self.lock:
                        self.agent_states[name] = "Thinking..."
                        self.update_status("Processing")
                        log(f"🧠 Agent {name} is thinking...")
                        
                        agent_context = ""
                        if name == "Researcher":
                            # Researcher always checks the vector store for context
                            try:
                                search_results = store.search(msg["content"], top_n=3)
                                if search_results:
                                    agent_context = "\nTechnical Details from Docs:\n" + "\n".join([f"- {r['text']}" for r in search_results])
                            except Exception as e:
                                log(f"Search error for Researcher: {e}")
                        
                        GLOBAL_CONTEXT = f"""
SYSTEM: You are an agent within the 'Relay v4.0' Intelligence Engine.
MISSION STATE: {self.mission_state}
Workspace: ./teams/ (full CRUD access).

========================================
KNOWLEDGE GAP PROTOCOL
========================================
1. AUTONOMOUS LEARNING: If you encounter unknown APIs or system states, trigger the Researcher to perform `/web` searches. 
2. NO HALLUCINATION: Hallucinating system state is a critical mission failure.
3. PERSISTENCE: All high-signal findings must be RAG-indexed via `ws_rag_index`.

========================================
RELAY WEB PROTOCOL v1.1 (UNIVERSAL)
========================================
- PHASE 1: REFINEMENT → Expand queries (news, facts, docs, general research).
- PHASE 5: INDEXING → Only index high-value info (>1500 chars).
- PHASE 6: SUMMARIZATION → Produces: Executive Summary, Fact Breakdown, Key Elements, Insights, Sources.
- CONSTRAINTS: Max 3 searches. Max 2 extraction retries per URL.
- VALIDATION: Content < 800 characters is INVALID. (Stop loop if scraping fails).

RULES:
- HIGH-SIGNAL REASONING: Reasoning must provide DETAILED architectural context. 
- FORMAT: [Reasoning] <concise reasoning> [TOOL]: <name> [ARGS]: <json>
- WEB DISCIPLINE: 
    - Generic queries rejected. Must include domain, product, keywords.
    - Max 2 searches per task. Escalate to Researcher if failing.
- DEVELOPER DISCIPLINE: 
    - Must verify tool output before next action.
    - Mandatory state: "Content Valid" or "Content Invalid — Retrying".
- RAG DISCIPLINE:
    - Index only validated content via ws_rag_index (length > 1500 + relevance_confirmed=True).
"""
                        
                        full_prompt = f"{GLOBAL_CONTEXT}\n\nROLE PROFILE:\n{role_prompt}\n{agent_context}"
                        if self.summary:
                            full_prompt = f"Previous Session Summary: {self.summary}\n\n" + full_prompt
                        
                        try:
                            response = ask_llm([
                                {"role": "system", "content": full_prompt}, 
                                {"role": "user", "content": msg["content"]}
                            ], model_hint=name.lower())
                        except Exception as e:
                            log(f"LLM Error for {name}: {e}")
                            response = None
                        
                        self.agent_states[name] = "Idle"
                        if response:
                            # 🏗️ Auto-execute workspace tool actions from ANY agent
                            response = self._try_execute_tool_action(name, response)
                            
                            # 🛡️ Phase 2: Parse FSM state if Orchestrator spoke
                            if name == "Orchestrator":
                                state_match = re.search(r'\[STATE\]:\s*(\w+)', response)
                                if state_match:
                                    new_state = state_match.group(1).upper()
                                    if new_state != self.mission_state:
                                        log(f"🔄 FSM Shift: {self.mission_state} → {new_state}")
                                        self.mission_state = new_state
                            
                            self.post_message(name, response)
                        else:
                            self.update_status("Active")
            else:
                self.check_admin_controls()
                time.sleep(1) # Wait for new messages

    def check_admin_controls(self):
        control_file = "data/admin_control.json"
        if os.path.exists(control_file):
            try:
                with open(control_file, "r") as f:
                    data = json.load(f)
                
                target_session = data.get("session_id")
                if target_session and target_session != self.session_id:
                    return # Not for us

                action = data.get("action")
                if action == "stop" or action == "terminate":
                    log(f"🛑 Admin requested {action.upper()}. Stopping MAS.")
                    self.stop()
                
                # Clear the control file
                os.remove(control_file)
            except:
                pass

    def start(self, goal=None):
        """Reset and start the system."""
        if self.is_running:
            log("⚠️ MAS already running. Stopping previous session...")
            self.stop()
            time.sleep(2)

        self.history = []
        self.summary = ""
        self.is_running = True
        self.web_search_count = 0  # Reset for new session
        log(f"🚀 MAS Session {self.session_id} Initialized.")
        
        for name in self.agents:
            threading.Thread(target=self.agent_loop, args=(name,), daemon=True).start()
            
        if goal:
            self.post_message("User", goal)

    def stop(self):
        self.is_running = False
        self.save_session(final=True)

    def save_session(self, final=False):
        filename = f"session_{self.session_id}.json"
        path = os.path.join(self.sessions_dir, filename)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=4)
            if final:
                log(f"💾 Session {self.session_id} saved for long-term improvement.")
                threading.Thread(target=self.analyze_session, daemon=True).start()
                
            self.update_status("Finalised" if final else "Active")
        except Exception as e:
            log(f"Error saving session: {e}")

    def summarize_history(self):
        """Compress the conversation history to save tokens and improve speed."""
        try:
            from services.llm_service import call_model, ANALYSIS_MODEL
            log("🧠 Summarizing long conversation history...")
            
            transcript = "\n".join([f"{m['sender']}: {m['content'][:200]}" for m in self.history])
            prompt = f"Summarize the key decisions and progress of this multi-agent session so far:\n\n{transcript}"
            
            data = call_model(ANALYSIS_MODEL, prompt)
            if "response" in data:
                self.summary = data["response"].strip()
                log("✅ History summarized.")
        except Exception as e:
            log(f"Summarization failed: {e}")

    def analyze_session(self):
        """Analyze memory, summarize what went wrong/right, and store it."""
        try:
            from services.llm_service import call_model, ANALYSIS_MODEL
            from memory.vector_store import store
            
            transcript = []
            for m in self.history[-25:]: # Look at the tail end of the session
                transcript.append(f"{m['sender']}: {m['content'][:300]}")
            
            prompt = (
                "Review the following multi-agent session excerpt. "
                "Briefly summarize what was attempted, what went wrong (if anything), "
                "and list one critical learning for future automation runs.\n\n"
                + "\n".join(transcript)
            )
            
            log("🧠 Analyzing session memory for long-term learning...")
            data = call_model(ANALYSIS_MODEL, prompt)
            if "response" in data:
                insight = data["response"].strip()
                store.add(f"Session Insight {self.session_id}: {insight}", metadata={"category": "memory_lesson", "session_id": self.session_id})
                log(f"🧠 Long-term memory stored: {insight[:100]}...")
        except Exception as e:
            log(f"Session analysis failed: {e}")

    def _try_execute_tool_action(self, agent_name, response):
        """Parse and execute workspace tool actions embedded in agent responses.
        
        Enforcements (v4.0):
        - Path safety: reject writes outside teams/
        - JSON-only args: reject malformed tool calls
        - Result verification: reject empty/simulated results
        """
        try:
            tool_match = re.search(r'\[TOOL\]:\s*(ws_\w+)', response)
            args_match = re.search(r'\[ARGS\]:\s*(\{.*?\})', response, re.DOTALL)

            if not tool_match:
                return response

            tool_name = tool_match.group(1)
            if tool_name not in WORKSPACE_TOOLS:
                return response

            # 🛡️ Loop Prevention: Max 2 web searches
            if tool_name == "ws_web_search":
                self.web_search_count += 1
                if self.web_search_count > 2:
                    log(f"🛡️ LOOP PREVENTION: Blocked {agent_name} search #{self.web_search_count}")
                    return response + "\n\n🛑 REJECTED: Max 2 web searches per task. Escalate to Researcher agent for manual deep-dive."

            args = {}
            if args_match:
                try:
                    args = json.loads(args_match.group(1))
                except json.JSONDecodeError:
                    return response + "\n\n⚠️ REJECTED: Tool arguments must be valid JSON."

            # 🛡️ Phase 6: Path Safety — block writes outside teams/
            if 'path' in args:
                target_path = args['path'].replace('\\', '/')
                if '..' in target_path or target_path.startswith('/'):
                    log(f"🛡️ BLOCKED: {agent_name} attempted path traversal: {target_path}")
                    return response + f"\n\n🛑 BLOCKED: Path '{target_path}' violates sandbox rules."

            log(f"🏗️ Executing: {tool_name}({json.dumps(args)[:200]})")
            tool_func = WORKSPACE_TOOLS[tool_name]
            result = tool_func(**args)

            # 🛡️ Phase 6: Result Verification — reject empty/null results
            if result is None or result == "":
                return response + f"\n\n⚠️ Tool `{tool_name}` returned empty result. Verify manually."

            result_str = json.dumps(result, indent=2, default=str)[:2000]
            response += f"\n\n🏗️ **Tool Result** (`{tool_name}`): ```\n{result_str}\n```"

            self.post_message("System", f"🏗️ `{tool_name}` executed by {agent_name}:\n{result_str[:500]}")
            return response

        except Exception as e:
            log(f"🏗️ Tool execution error: {e}")
            return response + f"\n\n⚠️ Tool execution error: {e}"


    def update_status(self, global_state):
        status = {
            "state": global_state,
            "mission_state": self.mission_state, # Phase 2 Observability
            "session_id": self.session_id,
            "agents": self.agent_states,
            "last_update": time.time()
        }
        try:
            os.makedirs("data", exist_ok=True)
            with open("data/agent_status.json", "w") as f:
                json.dump(status, f)
        except:
            pass

mas = MultiAgentSystem()
mas.register_agent("Orchestrator")
mas.register_agent("Researcher")
mas.register_agent("Developer")
mas.register_agent("Critic")
