from core.proposal_manager import approve_latest_proposal, reject_latest_proposal
from services.telegram_service import send_telegram_message

def handle_approval_workflow(text, chat_id):
    """
    Handles approval and rejection of latest proposals.
    """
    cmd = text.strip().upper()
    
    if cmd == "APPROVE":
        proposal_id = approve_latest_proposal()
        if proposal_id:
            send_telegram_message(f"✅ Proposal {proposal_id} approved.", chat_id=chat_id)
            return True
        else:
            send_telegram_message("No pending proposal found.", chat_id=chat_id)
            return False

    if cmd == "REJECT":
        proposal_id = reject_latest_proposal()
        if proposal_id:
            send_telegram_message(f"❌ Proposal {proposal_id} rejected.", chat_id=chat_id)
            return True
        else:
            send_telegram_message("No pending proposal found.", chat_id=chat_id)
            return False
            
    return None
