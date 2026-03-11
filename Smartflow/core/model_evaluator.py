from core.logger import log

SYSTEM_SPEC = {
    "ram_gb": 16,
    "vram_gb": 4,
    "cpu": "Ryzen 7",
    "storage_gb": 512
}

SAFE_RAM_BUFFER = 4  # Leave 4GB for system
MAX_SAFE_PARAMS = 7  # 7B safe ceiling for your hardware


def evaluate_model(model):

    compatibility = True
    reasons = []
    score = 0

    # VRAM Check
    if model["vram_required_gb"] > SYSTEM_SPEC["vram_gb"]:
        compatibility = False
        reasons.append("Insufficient VRAM")

    # RAM Check (leave buffer)
    if model["ram_required_gb"] > (SYSTEM_SPEC["ram_gb"] - SAFE_RAM_BUFFER):
        compatibility = False
        reasons.append("Insufficient available RAM")

    # Parameter Size Check
    if model["params"] > MAX_SAFE_PARAMS:
        compatibility = False
        reasons.append("Model too large for stable inference")

    # Scoring Logic
    if compatibility:
        score += 40

    if model.get("quantized", False):
        score += 25

    if model["params"] <= 7:
        score += 20

    if model.get("type") == "efficient":
        score += 15

    return {
        "name": model["name"],
        "compatible": compatibility,
        "score": score,
        "reasons": reasons
    }