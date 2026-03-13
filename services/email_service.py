import httpx

from config import settings
from logger import get_logger

logger = get_logger(__name__)


async def send_otp(email: str, otp: str) -> bool:
    """Send OTP to user's email via n8n webhook."""
    try:
        if not settings.EMAIL_N8N_WEBHOOK_URL:
            logger.warning("EMAIL_N8N_WEBHOOK_URL not configured, skipping OTP email")
            logger.info(f"OTP for {email}: {otp}")
            return False

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                settings.EMAIL_N8N_WEBHOOK_URL,
                json={
                    "email": email,
                    "otp": otp,
                    "subject": "Your OTP Code",
                },
            )
            response.raise_for_status()

        logger.info(f"OTP email sent to {email}")
        return True

    except Exception as e:
        logger.error(f"Failed to send OTP email to {email}: {str(e)}")
        return False
