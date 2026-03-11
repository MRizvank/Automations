from core.model_registry import get_available_models
from core.model_evaluator import evaluate_model
from services.telegram_service import send_telegram_message
import psutil



def get_system_specs():
    """
    Detect system RAM and GPU VRAM without GPUtil.
    Works on Windows with NVIDIA GPU.
    """

    # RAM
    ram_gb = round(psutil.virtual_memory().total / (1024 ** 3))

    # Try detecting NVIDIA GPU VRAM
    vram_gb = 0
    try:
        result = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
            encoding="utf-8"
        )
        vram_mb = int(result.strip().split("\n")[0])
        vram_gb = round(vram_mb / 1024)
    except Exception:
        # No NVIDIA GPU or nvidia-smi not installed
        vram_gb = 0

    return {
        "ram_gb": ram_gb,
        "vram_gb": vram_gb,
        "cpu": "Auto-detected"
    }
def run_llm_research(chat_id, require_tool_calling=True):

    system_specs = get_system_specs()

    # 🔍 Only fetch models compatible with tool calling if required
    models = get_available_models(
        only_tool_calling=require_tool_calling
    )

    if not models:
        send_telegram_message(
            "⚠ No models detected from registry.",
            chat_id=chat_id
        )
        return

    evaluated = []

    for model in models:

        # 🛑 Skip models that exceed hardware limits early
        if (
            model["ram_required_gb"] > system_specs["ram_gb"]
            or model["vram_required_gb"] > system_specs["vram_gb"]
        ):
            continue

        result = evaluate_model(model, system_specs=system_specs)
        evaluated.append(result)

    compatible_models = [
        m for m in evaluated if m.get("compatible")
    ]

    if not compatible_models:
        send_telegram_message(
            "❌ No compatible open-source LLM found for current hardware.",
            chat_id=chat_id
        )
        return

    # 🔥 Sort by overall score
    compatible_models.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    # 🧠 Build Report
    message = "🧠 LLM COMPATIBILITY REPORT\n"
    message += "━━━━━━━━━━━━━━━━━━━━━━\n\n"

    for model in compatible_models[:3]:
        message += (
            f"📌 Model: {model['name']}\n"
            f"⭐ Score: {model['score']}/100\n"
            f"🧩 Tool Calling: {'Yes' if model.get('tool_calling') else 'No'}\n"
            f"💾 RAM Required: {model['ram_required_gb']}GB\n"
            f"🎮 VRAM Required: {model['vram_required_gb']}GB\n"
            f"Compatibility: ✅\n\n"
        )

    message += "━━━━━━━━━━━━━━━━━━━━━━\n"
    message += "🖥 SYSTEM SPEC\n"
    message += (
        f"- RAM: {system_specs['ram_gb']}GB\n"
        f"- VRAM: {system_specs['vram_gb']}GB\n"
        f"- CPU: {system_specs['cpu']}\n"
        f"- Storage: 512GB SSD\n"
    )

    # 🚀 Add Recommendation Logic
    best_model = compatible_models[0]
    message += "\n━━━━━━━━━━━━━━━━━━━━━━\n"
    message += f"🏆 Recommended Model: {best_model['name']}\n"

    send_telegram_message(message, chat_id=chat_id)