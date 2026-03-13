"""
Google Gemini AI Service - Prompt Generation
Handles non-streaming prompt generation for video (structured JSON) and image (plain text)
with optional file attachments.
"""
import json
import asyncio
from typing import Optional, List, Tuple

from google import genai
from google.genai import types

from config import settings
from logger import get_logger
from schema.schemas import ClipsResponse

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


async def generate_video_prompt(
    query: str,
    video_duration: int = 8,
    attachments: Optional[List[dict]] = None,
    timeout_seconds: int = 300,
) -> Tuple[ClipsResponse, int, int]:
    """
    Generate structured video prompt with clip-by-clip breakdown using Gemini structured output.

    Args:
        query: User's video concept/idea
        video_duration: Total video duration in seconds (must be multiple of 8)
        attachments: Optional list of file attachment dicts
        timeout_seconds: Timeout for API call

    Returns:
        Tuple of (ClipsResponse Pydantic model, input_tokens, output_tokens)
    """
    client = _get_client()

    try:
        system_prompt = settings.get_video_prompt(
            user_query=query,
            video_duration=video_duration,
        )
        user_message = "Generate the comprehensive video prompt based on the concept above."

        contents = _build_contents_with_attachments(user_message, attachments)

        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.01,
            max_output_tokens=65536,
            response_mime_type="application/json",
            response_schema=ClipsResponse,
        )

        response = await asyncio.wait_for(
            client.aio.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=contents,
                config=config,
            ),
            timeout=timeout_seconds,
        )

        # Try parsed result first (Pydantic model)
        clips_response: ClipsResponse | None = response.parsed  # type: ignore

        # Fallback: parse from text if parsed is None
        if clips_response is None:
            logger.warning("Parsed is None, extracting JSON from text")
            text_content = response.text
            if text_content:
                json_data = json.loads(text_content)
                clips_response = ClipsResponse.model_validate(json_data)

        if clips_response is None:
            raise ValueError("Gemini returned empty or unparseable response")

        input_tokens = 0
        output_tokens = 0
        if response.usage_metadata:
            input_tokens = getattr(response.usage_metadata, 'prompt_token_count', 0) or 0
            output_tokens = getattr(response.usage_metadata, 'candidates_token_count', 0) or 0

        logger.info(
            f"Generated {clips_response.total_clips} clips for {clips_response.total_duration_seconds}s video. "
            f"Tokens: in={input_tokens}, out={output_tokens}"
        )

        return clips_response, input_tokens, output_tokens

    except asyncio.TimeoutError:
        logger.error(f"Video prompt generation timed out after {timeout_seconds} seconds")
        raise TimeoutError("Video prompt generation timed out")
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse video prompt JSON: {str(e)}")
        raise ValueError(f"Invalid JSON response from model: {str(e)}")
    except Exception as e:
        logger.error(f"Failed to generate video prompt: {str(e)}")
        raise


async def generate_image_prompt(
    query: str,
    attachments: Optional[List[dict]] = None,
    timeout_seconds: int = 300,
) -> Tuple[str, int, int]:
    """
    Generate a comprehensive image prompt from a user idea (plain text, non-streaming).

    Args:
        query: User's image concept/idea
        attachments: Optional list of file attachment dicts
        timeout_seconds: Timeout for API call

    Returns:
        Tuple of (prompt_text, input_tokens, output_tokens)
    """
    client = _get_client()

    try:
        system_prompt = settings.get_image_generation_prompt(user_query=query)
        user_message = "Generate the comprehensive image prompt based on the concept above."

        contents = _build_contents_with_attachments(user_message, attachments)

        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.01,
            max_output_tokens=10000,
        )

        response = await asyncio.wait_for(
            client.aio.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=contents,
                config=config,
            ),
            timeout=timeout_seconds,
        )

        text = response.text or ""
        if not text.strip():
            raise ValueError("Gemini returned empty prompt")

        input_tokens = 0
        output_tokens = 0
        if response.usage_metadata:
            input_tokens = getattr(response.usage_metadata, 'prompt_token_count', 0) or 0
            output_tokens = getattr(response.usage_metadata, 'candidates_token_count', 0) or 0

        logger.info(
            f"Generated image prompt. Tokens: in={input_tokens}, out={output_tokens}"
        )

        return text.strip(), input_tokens, output_tokens

    except asyncio.TimeoutError:
        logger.error(f"Image prompt generation timed out after {timeout_seconds} seconds")
        raise TimeoutError("Image prompt generation timed out")
    except Exception as e:
        logger.error(f"Failed to generate image prompt: {str(e)}")
        raise
