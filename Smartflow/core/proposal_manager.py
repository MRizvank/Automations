import os
import json
from datetime import datetime

PROPOSAL_FILE = "memory_store/proposals.json"

def save_proposal(data):
    proposal = {
        "id": int(datetime.now().timestamp()),
        "created_at": datetime.now().isoformat(),
        "status": "pending",
        "data": data
    }

    if os.path.exists(PROPOSAL_FILE):
        with open(PROPOSAL_FILE, "r") as f:
            proposals = json.load(f)
    else:
        proposals = []

    proposals.append(proposal)

    with open(PROPOSAL_FILE, "w") as f:
        json.dump(proposals, f, indent=2)

    return proposal["id"]


def approve_proposal(proposal_id):
    if not os.path.exists(PROPOSAL_FILE):
        return False

    with open(PROPOSAL_FILE, "r") as f:
        proposals = json.load(f)

    for p in proposals:
        if p["id"] == proposal_id:
            p["status"] = "approved"

    with open(PROPOSAL_FILE, "w") as f:
        json.dump(proposals, f, indent=2)

    return True