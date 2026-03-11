import requests
from typing import List, Dict
from core.logger import log

OLLAMA_API = "http://localhost:11434/api/tags"
OLLAMA_LIBRARY_SEARCH = "https://ollama.com/search?c=tools"

# ----------------------------------------
# Static curated baseline models (safe list)
# ----------------------------------------

BASE_MODELS: List[Dict] = [
    {
        "name": "qwen2.5:7b",
        "params": 7,
        "vram_required_gb": 4,
        "ram_required_gb": 8,
        "quantized": True,
        "tool_calling": True,
        "type": "general"
    },
    {
        "name": "mistral:7b",
        "params": 7,
        "vram_required_gb": 4,
        "ram_required_gb": 8,
        "quantized": True,
        "tool_calling": False,
        "type": "general"
    },
    {
        "name": "phi3:mini",
        "params": 3.8,
        "vram_required_gb": 3,
        "ram_required_gb": 6,
        "quantized": True,
        "tool_calling": False,
        "type": "efficient"
    }
]

# ----------------------------------------
# Known Tool-Calling Friendly Models
# (Curated for reliability)
# ----------------------------------------

TOOL_FRIENDLY_MODELS = [
    "qwen2.5",
    "qwen3",
    "llama3",
    "llama3.1",
    "llama3.2",
    "deepseek",
    "command-r",
    "mixtral"
]


# ----------------------------------------
# Fetch installed Ollama models
# ----------------------------------------

def fetch_installed_ollama_models() -> List[Dict]:
    """
    Fetch models currently installed in local Ollama instance.
    """
    try:
        response = requests.get(OLLAMA_API, timeout=10)
        response.raise_for_status()
        data = response.json()

        models = []
        for model in data.get("models", []):
            name = model.get("name")

            models.append({
                "name": name,
                "params": estimate_params_from_name(name),
                "vram_required_gb": estimate_vram_from_name(name),
                "ram_required_gb": estimate_ram_from_name(name),
                "quantized": True,
                "tool_calling": supports_tool_calling(name),
                "type": infer_model_type(name)
            })

        log(f"Discovered {len(models)} local Ollama models")
        return models

    except Exception as e:
        log(f"Failed to fetch Ollama models: {e}")
        return []


# ----------------------------------------
# Capability Detection Helpers
# ----------------------------------------

def supports_tool_calling(model_name: str) -> bool:
    """
    Basic heuristic: detect if model family is tool-friendly.
    """
    lower_name = model_name.lower()
    return any(keyword in lower_name for keyword in TOOL_FRIENDLY_MODELS)


def estimate_params_from_name(name: str) -> float:
    """
    Extract parameter size from model name (7b, 13b, etc.)
    """
    name = name.lower()
    if "7b" in name:
        return 7
    if "8b" in name:
        return 8
    if "13b" in name:
        return 13
    if "14b" in name:
        return 14
    if "30b" in name:
        return 30
    if "70b" in name:
        return 70
    if "mini" in name:
        return 3.8
    return 7  # default fallback


def estimate_vram_from_name(name: str) -> int:
    """
    Rough VRAM estimate for quantized models.
    """
    params = estimate_params_from_name(name)

    if params <= 4:
        return 3
    if params <= 8:
        return 5
    if params <= 14:
        return 8
    if params <= 30:
        return 16
    return 24


def estimate_ram_from_name(name: str) -> int:
    """
    Rough system RAM estimate.
    """
    vram = estimate_vram_from_name(name)
    return vram * 2


def infer_model_type(name: str) -> str:
    name = name.lower()

    if "code" in name:
        return "code"
    if "chat" in name:
        return "conversational"
    if "mini" in name:
        return "efficient"
    return "general"


# ----------------------------------------
# Merge & Deduplicate
# ----------------------------------------

def merge_models(local_models: List[Dict], base_models: List[Dict]) -> List[Dict]:
    """
    Merge local models with curated base list.
    Avoid duplicates.
    """
    combined = {model["name"]: model for model in base_models}

    for model in local_models:
        combined[model["name"]] = model

    return list(combined.values())


# ----------------------------------------
# Public API
# ----------------------------------------

def get_available_models(only_tool_calling: bool = False) -> List[Dict]:
    """
    Return all compatible models.
    If only_tool_calling=True, filters models that support tool calling.
    """

    log("Discovering available models...")

    local_models = fetch_installed_ollama_models()
    all_models = merge_models(local_models, BASE_MODELS)

    if only_tool_calling:
        filtered = [m for m in all_models if m["tool_calling"]]
        log(f"{len(filtered)} tool-calling compatible models found")
        return filtered

    return all_models