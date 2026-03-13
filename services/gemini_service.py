"""
Google Gemini AI Service - Prompt Generation
Handles non-streaming prompt generation for video and image with optional file attachments.
"""
from typing import Optional, List, Dict, Any

from google import genai
from google.genai import types

from config import settings
from logger import get_logger

logger = get_logger(__name__)


def _get_client() -> genai.Client:
    """Get a Gemini client with the configured API key."""
    return genai.Client(api_key=settings.GOOGLE_API_KEY)


def _build_contents_with_attachments(
    user_message: str,
    attachments: Optional[List[dict]] = None,
) -> list:
    """
    Build Gemini contents list with optional file attachments.

    Downloads files from S3 and converts to Gemini Part objects.
    Follows skill pattern: images/PDFs as from_bytes, text files as from_text.
    """
    from services.s3_service import get_file_bytes, get_text_file_content

    parts: List[types.Part] = []

    if attachments:
        for attachment in attachments:
            file_url = attachment.get("file_url", "")
            mime_type = attachment.get("mime_type", "")
            file_name = attachment.get("file_name", "unknown")

            if not file_url:
                continue

            if mime_type.startswith("image/"):
                file_bytes = get_file_bytes(file_url)
                if file_bytes:
                    parts.append(types.Part.from_bytes(data=file_bytes, mime_type=mime_type))
                    logger.info(f"Loaded image attachment: {file_name} ({len(file_bytes)} bytes)")
            elif mime_type in ('text/plain', 'text/markdown', 'text/csv'):
                text_content = get_text_file_content(file_url)
                if text_content:
                    parts.append(types.Part.from_text(
                        text=f"\n--- Content from {file_name} ---\n{text_content}\n--- End ---\n"
                    ))
                    logger.info(f"Loaded text attachment: {file_name}")
            elif mime_type == 'application/pdf':
                file_bytes = get_file_bytes(file_url)
                if file_bytes:
                    parts.append(types.Part.from_bytes(data=file_bytes, mime_type=mime_type))
                    logger.info(f"Loaded PDF attachment: {file_name} ({len(file_bytes)} bytes)")

    parts.append(types.Part.from_text(text=user_message))
    return [types.Content(role="user", parts=parts)]


async def generate_prompt(
    query: str,
    prompt_type: str = "video",
    attachments: Optional[List[dict]] = None,
) -> Dict[str, Any]:
    """
    Generate a detailed prompt from a simple user idea (non-streaming).
    Optionally accepts file attachments (images/PDFs) for context.

    Args:
        query: User's simple idea/concept
        prompt_type: Type of prompt - "video" or "image"
        attachments: Optional list of file attachment dicts with file_url, mime_type, file_name

    Returns:
        Dict with content (generated prompt text) and token usage
    """
    client = _get_client()

    try:
        if prompt_type == "image":
            system_prompt = settings.get_image_generation_prompt(user_query=query)
            user_message = "Generate the comprehensive image prompt based on the concept above."
        else:
            system_prompt = settings.get_video_quick_prompt(user_query=query)
            user_message = "Generate the comprehensive video prompt based on the concept above."

        contents = _build_contents_with_attachments(user_message, attachments)

        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.01,
            max_output_tokens=10000,
        )

        response = await client.aio.models.generate_content(
            model=settings.SCRIPT_MODEL,
            contents=contents,
            config=config,
        )

        text = response.text or ""

        input_tokens = 0
        output_tokens = 0
        if response.usage_metadata:
            input_tokens = getattr(response.usage_metadata, 'prompt_token_count', 0) or 0
            output_tokens = getattr(response.usage_metadata, 'candidates_token_count', 0) or 0

        logger.info(
            f"Generated {prompt_type} prompt. "
            f"Tokens: in={input_tokens}, out={output_tokens}"
        )

        return {
            "content": text,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
        }

    except Exception as e:
        logger.error(f"Failed to generate prompt: {str(e)}")
        raise
