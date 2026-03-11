import os
import json
from datetime import datetime

PROPOSAL_FILE = "data/proposals.json"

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

    found = False
    for p in proposals:
        if p["id"] == proposal_id:
            p["status"] = "approved"
            found = True

    if found:
        with open(PROPOSAL_FILE, "w") as f:
            json.dump(proposals, f, indent=2)
        return True
    return False


def get_latest_pending_proposal():
    if not os.path.exists(PROPOSAL_FILE):
        return None
    with open(PROPOSAL_FILE, "r") as f:
        proposals = json.load(f)
    pending = [p for p in proposals if p["status"] == "pending"]
    return pending[-1] if pending else None


def approve_latest_proposal():
    if not os.path.exists(PROPOSAL_FILE):
        return None

    with open(PROPOSAL_FILE, "r") as f:
        proposals = json.load(f)

    # Find latest pending proposal
    for p in reversed(proposals):
        if p.get("status") == "pending":
            p["status"] = "approved"

            with open(PROPOSAL_FILE, "w") as f:
                json.dump(proposals, f, indent=2)

            return p["id"]

    return None


def reject_latest_proposal():
    if not os.path.exists(PROPOSAL_FILE):
        return None

    with open(PROPOSAL_FILE, "r") as f:
        proposals = json.load(f)

    # Find latest pending proposal
    for p in reversed(proposals):
        if p.get("status") == "pending":
            p["status"] = "rejected"

            with open(PROPOSAL_FILE, "w") as f:
                json.dump(proposals, f, indent=2)

            return p["id"]

    return None

