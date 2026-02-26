import os
import json
from datetime import datetime

FILE_PROPOSAL_FILE = "memory_store/file_proposals.json"

def save_file_proposal(action_data):
    proposal = {
        "id": int(datetime.now().timestamp()),
        "created_at": datetime.now().isoformat(),
        "status": "pending",
        "action": action_data
    }

    if os.path.exists(FILE_PROPOSAL_FILE):
        with open(FILE_PROPOSAL_FILE, "r") as f:
            proposals = json.load(f)
    else:
        proposals = []

    proposals.append(proposal)

    with open(FILE_PROPOSAL_FILE, "w") as f:
        json.dump(proposals, f, indent=2)

    return proposal["id"]


def update_file_proposal_status(proposal_id, status):
    if not os.path.exists(FILE_PROPOSAL_FILE):
        return False

    with open(FILE_PROPOSAL_FILE, "r") as f:
        proposals = json.load(f)

    for p in proposals:
        if p["id"] == proposal_id:
            p["status"] = status

    with open(FILE_PROPOSAL_FILE, "w") as f:
        json.dump(proposals, f, indent=2)

    return True


def get_proposal_by_id(proposal_id):
    if not os.path.exists(FILE_PROPOSAL_FILE):
        return None

    with open(FILE_PROPOSAL_FILE, "r") as f:
        proposals = json.load(f)

    for p in proposals:
        if p["id"] == proposal_id:
            return p

    return None