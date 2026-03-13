from enum import Enum

from fastapi import APIRouter, HTTPException, Depends, Request, Query
from models.auth import get_current_user, User
from schema.schemas import (
    COMMON_ERROR_RESPONSES,
    BadRequestResponse,
    PresignedUploadResponse,
    PresignedUploadData,
)
from services.s3_service import create_presigned_post, get_full_s3_url
from error import AppException, BadRequestException
from limiter import limiter
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/uploads", tags=["Uploads"])


class UploadFolder(str, Enum):
    """Upload folder types for S3 storage."""
    attachment = "attachment"
    avatar = "avatar"


@router.get(
    "/presigned-url",
    response_model=PresignedUploadResponse,
    summary="Get presigned upload URL",
    responses={
        **COMMON_ERROR_RESPONSES,
        200: {
            "model": PresignedUploadResponse,
            "description": "Presigned upload URL generated successfully",
        },
        400: {
            "model": BadRequestResponse,
            "description": "Invalid file type or missing parameters",
        },
    },
)
@limiter.limit("30/minute")
async def get_presigned_upload_url(
    request: Request,
    file_name: str = Query(..., min_length=1, max_length=500, description="Original file name with extension"),
    file_type: str = Query(..., description="MIME type of the file (e.g. image/png, application/pdf)"),
    folder: UploadFolder = Query(default=UploadFolder.attachment, description="S3 folder to upload to"),
    current_user: User = Depends(get_current_user),
) -> PresignedUploadResponse:
    """
    Generate a presigned URL for uploading files to S3.

    - **file_name** (query, required): Original file name with extension
    - **file_type** (query, required): MIME type (image/png, image/jpeg, application/pdf, etc.)
    - **folder** (query, optional): Values: `attachment`, `avatar`. Default: `attachment`
    """
    try:
        presigned_data, object_key = create_presigned_post(
            user_id=str(current_user.user_id),
            file_name=file_name,
            content_type=file_type,
            upload_folder=folder.value,
        )

        if not presigned_data or not object_key:
            raise BadRequestException("Invalid file type or upload failed")

        file_url = get_full_s3_url(object_key)

        return PresignedUploadResponse(
            success=True,
            message="Presigned upload URL generated successfully",
            data=PresignedUploadData(
                base_url=presigned_data["url"],
                fields=presigned_data["fields"],
                object_key=object_key,
                file_url=file_url,
            ),
        )
    except (HTTPException, AppException):
        raise
    except Exception as e:
        logger.error(f"Presigned upload URL error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
