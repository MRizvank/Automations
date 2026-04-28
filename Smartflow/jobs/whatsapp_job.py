from services.whatsapp_service import send_image_to_group, send_text_to_group
from core.logger import log

def run_whatsapp_image_job():
    try:
        log("📤 Running WhatsApp Image Job...")

        send_image_to_group(
            group_name="Finsera - Sales Force",
            image_path="image.jpg"
        )

        log("✅ WhatsApp image sent successfully")

    except Exception as e:
        log(f"❌ WhatsApp job failed: {e}")


def run_whatsapp_text_job(message="🧪 Testing message from WhatsApp Job"):
    """Send a text message to WhatsApp group"""
    try:
        log("📤 Running WhatsApp Text Job...")

        send_text_to_group(
            group_name="Finsera - Sales Force",
            message=message
        )

        log("✅ WhatsApp message sent successfully")

    except Exception as e:
        log(f"❌ WhatsApp text job failed: {e}")


if __name__ == "__main__":
    run_whatsapp_text_job()