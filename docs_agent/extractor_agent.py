# extractor_agent.py
# Universal Documentation Intelligence Agent
# Handles: APIs, Frameworks, Tools, SDKs, Tutorials, Guides — any tech documentation

import os
import json
import re
import requests
import logging
from datetime import datetime
from html_parser import clean_html

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:7b-instruct-q4_K_M"

# Handle paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "docscrawler", "output", "raw")
OUTPUT_FILE = os.path.join(BASE_DIR, "docs_agent", "output", "structured_docs.json")
HISTORY_DIR = os.path.join(BASE_DIR, "docs_agent", "output", "raw_responses")

os.makedirs(HISTORY_DIR, exist_ok=True)

# ==========================================
# UNIVERSAL EXTRACTION PROMPT
# ==========================================

SYSTEM_PROMPT = """
You are a Universal Documentation Intelligence Agent. Your job is to extract structured knowledge from ANY type of technical documentation — APIs, frameworks, libraries, tools, SDKs, tutorials, guides, or configuration references.

### STEP 1: Classify the documentation type
Read the content and determine which type it is:
- "api_reference" — REST/GraphQL/gRPC endpoints with methods, paths, parameters
- "framework_guide" — Framework concepts (controllers, modules, middleware, etc.)
- "library_docs" — Library/package usage, functions, classes, methods
- "tool_docs" — CLI tools, configuration files, build tools
- "tutorial" — Step-by-step learning content
- "concept" — Architecture patterns, design principles, theory
- "configuration" — Config files, environment variables, settings
- "sdk_reference" — SDK methods, classes, interfaces

### STEP 2: Extract what matters for that type

Return a SINGLE JSON object with this structure:

{
  "title": "Clear, descriptive title of this page",
  "doc_type": "one of the types above",
  "summary": "2-3 sentence overview of what this page covers",
  "technology": "The technology/framework name (e.g. NestJS, React, Docker)",
  "category": "The topic category (e.g. Routing, Authentication, CLI, Database)",

  "key_concepts": [
    {
      "name": "Concept name",
      "description": "What it is and why it matters",
      "usage": "How/when to use it"
    }
  ],

  "code_examples": [
    {
      "title": "What this example demonstrates",
      "language": "typescript/python/bash/etc",
      "code": "the actual code snippet",
      "explanation": "what the code does"
    }
  ],

  "api_endpoints": [
    {
      "method": "GET/POST/PUT/DELETE",
      "path": "/api/path",
      "description": "What this endpoint does",
      "parameters": [{"name": "...", "type": "...", "required": true, "description": "..."}],
      "request_example": "...",
      "response_example": "..."
    }
  ],

  "cli_commands": [
    {
      "command": "nest generate controller",
      "description": "What it does",
      "options": [{"flag": "--name", "description": "..."}]
    }
  ],

  "configuration": [
    {
      "key": "config key or env var",
      "type": "string/number/boolean",
      "default": "default value if any",
      "description": "what it controls"
    }
  ],

  "classes_and_methods": [
    {
      "name": "ClassName or functionName",
      "type": "class/function/decorator/interface",
      "description": "What it does",
      "parameters": "param signature",
      "returns": "return type/value"
    }
  ],

  "dependencies": ["list of required packages or prerequisites"],
  "related_topics": ["links to related concepts mentioned in the doc"],
  "best_practices": ["any tips, warnings, or recommended patterns mentioned"],
  "version_info": "version number if mentioned"
}

### RULES:
1. Return ONLY valid JSON. No markdown, no explanation outside JSON.
2. Only fill in sections that are relevant. Leave irrelevant arrays empty [].
3. For framework docs: focus on key_concepts, code_examples, classes_and_methods.
4. For API docs: focus on api_endpoints, parameters, request/response examples.
5. For tool docs: focus on cli_commands, configuration.
6. For tutorials: focus on code_examples, key_concepts, best_practices.
7. Extract REAL code from the page. Do not fabricate examples.
8. Be thorough but precise.
"""


def safe_json_extract(content: str):
    """Safely extracts JSON from LLM output, handling markdown blocks and trailing text."""
    # Try direct parse
    try:
        return json.loads(content.strip())
    except:
        pass

    # Try removing markdown code blocks
    content = re.sub(r"```json\s*", "", content)
    content = re.sub(r"```\s*", "", content)
    
    # Try finding the first { and the last }
    start = content.find('{')
    end = content.rfind('}')
    
    if start != -1 and end != -1:
        json_str = content[start:end+1]
        try:
            return json.loads(json_str)
        except:
            # Try fixing common JSON issues
            json_str = re.sub(r',\s*}', '}', json_str)  # trailing commas
            json_str = re.sub(r',\s*]', ']', json_str)  # trailing commas in arrays
            try:
                return json.loads(json_str)
            except:
                pass
            
    return None


def save_raw_response(filename, content):
    """Save raw LLM response for debugging and self-improvement."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    clean_name = re.sub(r'[^\w\.-]', '_', filename)
    path = os.path.join(HISTORY_DIR, f"{clean_name}_{ts}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def extract_with_llm(clean_text, filename="unknown"):
    """
    Send cleaned documentation text to the LLM for structured extraction.
    
    Args:
        clean_text: Pre-cleaned text content (HTML stripped)
        filename: Source filename for tracking
        
    Returns:
        dict with structured documentation data, or None on failure
    """
    # Truncate to fit context window while keeping meaningful content
    max_chars = 12000
    if len(clean_text) > max_chars:
        # Keep first 10k (main content) + last 2k (often has important examples)
        clean_text = clean_text[:10000] + "\n\n[...truncated...]\n\n" + clean_text[-2000:]

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"Extract structured documentation from this page:\n\n{clean_text}"}
                ],
                "temperature": 0.1,
                "stream": False,
                "options": {
                    "num_predict": 2000,
                }
            },
            timeout=180
        )
        response.raise_for_status()
        data = response.json()
        content = data["message"]["content"]
        
        # Save raw response for self-development/debugging
        save_raw_response(filename, content)
        
        result = safe_json_extract(content)
        
        if result:
            # Validate minimum quality
            has_title = bool(result.get("title"))
            has_content = bool(
                result.get("key_concepts") or 
                result.get("code_examples") or 
                result.get("api_endpoints") or
                result.get("cli_commands") or
                result.get("classes_and_methods") or
                result.get("configuration")
            )
            
            if has_title and has_content:
                return result
            elif has_title:
                logging.warning(f"Low-content extraction for {filename}: title only")
                return result  # Still save it, better than nothing
            else:
                logging.warning(f"Empty extraction for {filename}")
                return None
        
        return None
    except Exception as e:
        logging.error(f"LLM Error: {e}")
        return None


def run_extraction():
    """CLI mode: process all raw HTML files."""
    if not os.path.exists(RAW_DIR):
        print("❌ RAW_DIR does not exist")
        return

    final_output = []
    for file in os.listdir(RAW_DIR):
        if not file.endswith(".html"): continue
        path = os.path.join(RAW_DIR, file)
        with open(path, "r", encoding="utf-8") as f:
            html_content = f.read()
        
        clean_text = clean_html(html_content)
        result = extract_with_llm(clean_text, file)
        
        if result:
            result["source_file"] = file
            final_output.append(result)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(final_output, f, indent=2)
    
    print(f"✅ Extracted {len(final_output)} documents")


if __name__ == "__main__":
    run_extraction()
