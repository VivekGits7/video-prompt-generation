from fastapi import APIRouter, HTTPException, Depends, Request, Query

from models.auth import User, get_current_user
from models.prompt import PromptHistory
from services.gemini_service import generate_video_prompt, generate_image_prompt
from limiter import limiter
from logger import get_logger
from error import AppException, BadRequestException, NotFoundException, validate_uuid
from schema.schemas import (
    QuickPromptRequest,
    GeneratePromptResponse,
    GeneratePromptData,
    PromptHistoryItem,
    PromptHistoryListResponse,
    PromptHistoryDetailResponse,
    COMMON_ERROR_RESPONSES,
    BadRequestResponse,
    BadGatewayResponse,
    NotFoundResponse,
)
from schema.response import BaseResponse

logger = get_logger(__name__)

router = APIRouter(prefix="/api/prompt", tags=["Prompt"])


@router.post(
    "/generate",
    response_model=GeneratePromptResponse,
    summary="Generate prompt",
    responses={
        **COMMON_ERROR_RESPONSES,
        200: {
            "model": GeneratePromptResponse,
            "description": "Prompt generated successfully",
        },
        400: {
            "model": BadRequestResponse,
            "description": "Invalid input data",
        },
        502: {
            "model": BadGatewayResponse,
            "description": "Gemini API failed",
        },
    },
)
@limiter.limit("30/minute")
async def generate_prompt_endpoint(
    request: Request,
    data: QuickPromptRequest,
    prompt_type: str = Query(default="video", description="Type of prompt to generate. Values: `video`, `image`"),
    current_user: User = Depends(get_current_user),
) -> GeneratePromptResponse:
    """
    Generate a detailed prompt from a simple idea and save to history.

    - **query** (str, required): Simple idea/concept (1-2000 chars)
    - **video_duration** (int, optional): Video duration in seconds (multiple of 8, max 600). Default: `8`. Only used for video prompts.
    - **prompt_type** (query, optional): Values: `video`, `image`. Default: `video`
    - **attachments** (list, optional): File attachments (images/PDFs) as S3 URLs for context
    """
    try:
        if prompt_type not in ("video", "image"):
            raise BadRequestException("prompt_type must be 'video' or 'image'")

        user_id = str(current_user.user_id)

        # Convert attachments to list of dicts for gemini service
        attachment_dicts = None
        if data.attachments:
            attachment_dicts = [a.model_dump() for a in data.attachments]

        if prompt_type == "video":
            # Generate structured video prompt (ClipsResponse)
            clips_response, input_tokens, output_tokens = await generate_video_prompt(
                query=data.query,
                video_duration=data.video_duration,
                attachments=attachment_dicts,
            )
            response_data = clips_response.model_dump()
            video_duration = data.video_duration
        else:
            # Generate plain text image prompt
            prompt_text, input_tokens, output_tokens = await generate_image_prompt(
                query=data.query,
                attachments=attachment_dicts,
            )
            response_data = {"content": prompt_text}
            video_duration = None

        # Save to prompt history
        prompt_entry = await PromptHistory.create(
            user_id=user_id,
            query_text=data.query,
            prompt_type=prompt_type,
            response=response_data,
            attachments=attachment_dicts,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            video_duration=video_duration,
        )

        return GeneratePromptResponse(
            success=True,
            message="Prompt generated successfully",
            data=GeneratePromptData(
                prompt_id=str(prompt_entry.prompt_id),
                response=response_data,
                prompt_type=prompt_type,
                video_duration=video_duration,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
            ),
        )
    except (HTTPException, AppException):
        raise
    except Exception as e:
        logger.error(f"Prompt generation error: {str(e)}")
        raise HTTPException(status_code=502, detail="Failed to generate prompt")


@router.get(
    "/history",
    response_model=PromptHistoryListResponse,
    summary="Get prompt history",
    responses={
        **COMMON_ERROR_RESPONSES,
        200: {
            "model": PromptHistoryListResponse,
            "description": "Paginated list of user's generated prompts",
        },
    },
)
@limiter.limit("30/minute")
async def get_prompt_history(
    request: Request,
    limit: int = Query(default=50, ge=1, le=100, description="Items per page"),
    offset: int = Query(default=0, ge=0, description="Number of items to skip"),
    current_user: User = Depends(get_current_user),
) -> PromptHistoryListResponse:
    """
    Get the authenticated user's prompt generation history.

    - **limit** (query, optional): Items per page (1-100). Default: `50`
    - **offset** (query, optional): Skip items. Default: `0`
    """
    try:
        user_id = str(current_user.user_id)
        prompts = await PromptHistory.get_user_history(user_id, limit=limit, offset=offset)
        total = await PromptHistory.count_user_history(user_id)

        return PromptHistoryListResponse(
            success=True,
            message=f"Found {total} prompts",
            data=[
                PromptHistoryItem(
                    prompt_id=str(p.prompt_id),
                    query=p.query,
                    prompt_type=p.prompt_type,
                    video_duration=p.video_duration,
                    response=p.response if isinstance(p.response, dict) else {},
                    attachments=p.attachments if isinstance(p.attachments, list) else [],
                    input_tokens=p.input_tokens,
                    output_tokens=p.output_tokens,
                    created_at=p.created_at.isoformat() if p.created_at else None,
                )
                for p in prompts
            ],
            total=total,
            limit=limit,
            offset=offset,
        )
    except (HTTPException, AppException):
        raise
    except Exception as e:
        logger.error(f"Get prompt history error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/history/{prompt_id}",
    response_model=PromptHistoryDetailResponse,
    summary="Get prompt detail",
    responses={
        **COMMON_ERROR_RESPONSES,
        200: {
            "model": PromptHistoryDetailResponse,
            "description": "Prompt detail retrieved",
        },
        400: {
            "model": BadRequestResponse,
            "description": "Invalid prompt_id format",
        },
        404: {
            "model": NotFoundResponse,
            "description": "Prompt not found",
        },
    },
)
@limiter.limit("30/minute")
async def get_prompt_detail(
    request: Request,
    prompt_id: str,
    current_user: User = Depends(get_current_user),
) -> PromptHistoryDetailResponse:
    """
    Get a single prompt by ID.

    - **prompt_id** (path): Prompt UUID
    """
    try:
        validate_uuid((prompt_id, "prompt_id"))

        user_id = str(current_user.user_id)
        prompt = await PromptHistory.find_by_id_and_user(prompt_id, user_id)
        if not prompt:
            raise NotFoundException("Prompt not found")

        return PromptHistoryDetailResponse(
            success=True,
            message="Prompt retrieved successfully",
            data=PromptHistoryItem(
                prompt_id=str(prompt.prompt_id),
                query=prompt.query,
                prompt_type=prompt.prompt_type,
                video_duration=prompt.video_duration,
                response=prompt.response if isinstance(prompt.response, dict) else {},
                attachments=prompt.attachments if isinstance(prompt.attachments, list) else [],
                input_tokens=prompt.input_tokens,
                output_tokens=prompt.output_tokens,
                created_at=prompt.created_at.isoformat() if prompt.created_at else None,
            ),
        )
    except (HTTPException, AppException):
        raise
    except Exception as e:
        logger.error(f"Get prompt detail error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete(
    "/history/{prompt_id}",
    response_model=BaseResponse,
    summary="Delete prompt",
    responses={
        **COMMON_ERROR_RESPONSES,
        200: {
            "model": BaseResponse,
            "description": "Prompt deleted successfully",
        },
        400: {
            "model": BadRequestResponse,
            "description": "Invalid prompt_id format",
        },
        404: {
            "model": NotFoundResponse,
            "description": "Prompt not found",
        },
    },
)
@limiter.limit("10/minute")
async def delete_prompt(
    request: Request,
    prompt_id: str,
    current_user: User = Depends(get_current_user),
) -> BaseResponse:
    """
    Delete a prompt from history.

    - **prompt_id** (path): Prompt UUID
    """
    try:
        validate_uuid((prompt_id, "prompt_id"))

        user_id = str(current_user.user_id)
        prompt = await PromptHistory.find_by_id_and_user(prompt_id, user_id)
        if not prompt:
            raise NotFoundException("Prompt not found")

        await prompt.delete()

        return BaseResponse(
            success=True,
            message="Prompt deleted successfully",
        )
    except (HTTPException, AppException):
        raise
    except Exception as e:
        logger.error(f"Delete prompt error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
