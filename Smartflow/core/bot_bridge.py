import queue
import time
from services.telegram_service import send_telegram_message

# Shared dictionary to store input queues for active jobs
# Key: chat_id, Value: queue.Queue
_input_queues = {}

def get_user_input(chat_id, prompt, reply_markup=None):
    """
    Sends a message to the user and waits for a reply.
    This function blocks the thread it's called from.
    """
    # Initialize queue for this chat
    q = queue.Queue()
    _input_queues[chat_id] = q
    
    # Send the prompt
    send_telegram_message(prompt, reply_markup=reply_markup, chat_id=chat_id)
    
    # Wait for response (blocking)
    try:
        response = q.get(timeout=300) # 5 minute timeout
        return response
    except queue.Empty:
        send_telegram_message("⚠️ Timeout: No response received within 5 minutes.", chat_id=chat_id)
        return None
    finally:
        # Cleanup
        if chat_id in _input_queues:
            del _input_queues[chat_id]

def feed_input(chat_id, text):
    """
    Feeds text into a waiting job's queue.
    Returns True if a job was waiting, False otherwise.
    """
    if chat_id in _input_queues:
        _input_queues[chat_id].put(text)
        return True
    return False

def is_waiting(chat_id):
    """Checks if a job is currently waiting for input from this chat."""
    return chat_id in _input_queues
