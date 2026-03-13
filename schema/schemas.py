from pydantic import BaseModel, Field, ConfigDict, field_validator, EmailStr
from typing import Optional, List

from schema.response import (
    BaseResponse,
    COMMON_ERROR_RESPONSES,
    BadRequestResponse,
    UnauthorizedResponse,
    ForbiddenResponse,
    NotFoundResponse,
    ConflictResponse,
    ValidationErrorResponse,
    RateLimitResponse,
    InternalServerErrorResponse,
    BadGatewayResponse,
    ServiceUnavailableResponse,
)


# ==================== AUTH REQUEST SCHEMAS ====================


class SendOTPRequest(BaseModel):
    """Request body for sending OTP."""
    email: EmailStr = Field(
        ...,
        description="User's email address",
        examples=["john@example.com"],
    )


class VerifyOTPRequest(BaseModel):
    """Request body for verifying OTP."""
    email: EmailStr = Field(
        ...,
        description="User's email address",
        examples=["john@example.com"],
    )
    otp: str = Field(
        ...,
        min_length=6,
        max_length=6,
        description="6-digit OTP code",
        examples=["123456"],
    )


class SignupRequest(BaseModel):
    """Request body for user signup."""
    full_name: str = Field(
        ...,
        min_length=2,
        max_length=255,
        description="User's full name",
        examples=["John Doe"],
    )
    email: EmailStr = Field(
        ...,
        description="User's email address",
        examples=["john@example.com"],
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password (min 8 characters)",
        examples=["SecureP@ss123"],
    )
    phone_number: Optional[str] = Field(
        None,
        max_length=20,
        description="User's phone number",
        examples=["+1234567890"],
    )
    avatar_url: Optional[str] = Field(
        None,
        description="URL to user's avatar image",
        examples=["https://example.com/avatar.jpg"],
    )

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name cannot be empty")
        return v


class SetPasswordRequest(BaseModel):
    """Request body for setting new password (forgot password flow)."""
    email: EmailStr = Field(
        ...,
        description="User's email address",
        examples=["john@example.com"],
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="New password (min 8 characters)",
        examples=["NewSecureP@ss123"],
    )
    confirm_new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Confirm new password (must match new_password)",
        examples=["NewSecureP@ss123"],
    )


class UpdateProfileRequest(BaseModel):
    """Request body for updating user profile."""
    full_name: Optional[str] = Field(
        None,
        min_length=2,
        max_length=255,
        description="Updated full name",
        examples=["John Doe"],
    )
    phone_number: Optional[str] = Field(
        None,
        max_length=20,
        description="Updated phone number",
        examples=["+1234567890"],
    )
    avatar_url: Optional[str] = Field(
        None,
        description="Updated avatar URL",
        examples=["https://example.com/avatar.jpg"],
    )


# ==================== AUTH RESPONSE DATA MODELS ====================


class UserProfile(BaseModel):
    """Typed user profile data model."""
    user_id: str = Field(..., description="Unique UUID of the user", examples=["c9636f46-1080-4729-8f88-d2acd16fcfe7"])
    full_name: str = Field(..., description="User's full name", examples=["John Doe"])
    email: str = Field(..., description="User's email address", examples=["john@example.com"])
    phone_number: Optional[str] = Field(None, description="User's phone number", examples=["+1234567890"])
    avatar_url: Optional[str] = Field(None, description="URL to user's avatar image", examples=["https://example.com/avatar.jpg"])
    is_verified: bool = Field(..., description="Whether the user's email is verified", examples=[True])
    created_at: Optional[str] = Field(None, description="ISO 8601 timestamp of account creation", examples=["2025-01-15T10:30:00"])
    updated_at: Optional[str] = Field(None, description="ISO 8601 timestamp of last update", examples=["2025-01-15T10:30:00"])
    last_login_at: Optional[str] = Field(None, description="ISO 8601 timestamp of last login", examples=["2025-01-15T10:30:00"])


# ==================== AUTH RESPONSE SCHEMAS ====================


class SendOTPResponse(BaseResponse):
    """Response returned after sending OTP."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "OTP sent successfully",
            }
        }
    )


class VerifyOTPResponse(BaseResponse):
    """Response returned after verifying OTP."""
    is_verified: bool = Field(..., description="Whether the OTP was verified successfully", examples=[True])

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "OTP verified successfully",
                "is_verified": True,
            }
        }
    )


class SignupResponse(BaseModel):
    """Response returned after successful signup."""
    success: bool = Field(default=True, description="Whether signup was successful")
    message: str = Field(..., description="Signup result message", examples=["Signup successful"])
    access_token: str = Field(..., description="JWT access token", examples=["eyJhbGciOiJIUzI1NiIs..."])
    token_type: str = Field(default="bearer", description="Token type", examples=["bearer"])
    user: UserProfile = Field(..., description="User profile data")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "Signup successful",
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "user": {
                    "user_id": "c9636f46-1080-4729-8f88-d2acd16fcfe7",
                    "full_name": "John Doe",
                    "email": "john@example.com",
                    "phone_number": "+1234567890",
                    "avatar_url": None,
                    "is_verified": True,
                    "created_at": "2025-01-15T10:30:00",
                    "updated_at": "2025-01-15T10:30:00",
                    "last_login_at": "2025-01-15T10:30:00",
                },
            }
        }
    )


class LoginResponse(BaseModel):
    """Response returned after successful login."""
    success: bool = Field(default=True, description="Whether login was successful")
    message: str = Field(..., description="Login result message", examples=["Login successful"])
    access_token: str = Field(..., description="JWT access token", examples=["eyJhbGciOiJIUzI1NiIs..."])
    token_type: str = Field(default="bearer", description="Token type", examples=["bearer"])
    user: UserProfile = Field(..., description="User profile data")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "Login successful",
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "user": {
                    "user_id": "c9636f46-1080-4729-8f88-d2acd16fcfe7",
                    "full_name": "John Doe",
                    "email": "john@example.com",
                    "phone_number": "+1234567890",
                    "avatar_url": None,
                    "is_verified": True,
                    "created_at": "2025-01-15T10:30:00",
                    "updated_at": "2025-01-15T10:30:00",
                    "last_login_at": "2025-01-15T10:30:00",
                },
            }
        }
    )


class SetPasswordResponse(BaseResponse):
    """Response returned after setting new password."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "Password set successful. You can now login with your new password.",
            }
        }
    )


class ProfileResponse(BaseResponse):
    """Response returned for user profile retrieval."""
    user: UserProfile = Field(..., description="User profile data")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "Profile retrieved successfully",
                "user": {
                    "user_id": "c9636f46-1080-4729-8f88-d2acd16fcfe7",
                    "full_name": "John Doe",
                    "email": "john@example.com",
                    "phone_number": "+1234567890",
                    "avatar_url": None,
                    "is_verified": True,
                    "created_at": "2025-01-15T10:30:00",
                    "updated_at": "2025-01-15T10:30:00",
                    "last_login_at": "2025-01-15T10:30:00",
                },
            }
        }
    )


class UpdateProfileResponse(BaseResponse):
    """Response returned after updating user profile."""
    user: UserProfile = Field(..., description="Updated user profile data")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "Profile updated successfully",
                "user": {
                    "user_id": "c9636f46-1080-4729-8f88-d2acd16fcfe7",
                    "full_name": "John Doe",
                    "email": "john@example.com",
                    "phone_number": "+1234567890",
                    "avatar_url": "https://example.com/avatar.jpg",
                    "is_verified": True,
                    "created_at": "2025-01-15T10:30:00",
                    "updated_at": "2025-01-15T11:00:00",
                    "last_login_at": "2025-01-15T10:30:00",
                },
            }
        }
    )


# ==================== GEMINI STRUCTURED OUTPUT SCHEMAS ====================
# These are passed as response_schema to Gemini for structured JSON output


class ClipItem(BaseModel):
    """Individual video clip with fixed 8-second duration.
    Used as Gemini structured output schema."""
    clip_number: int = Field(..., ge=1, description="Sequential clip number starting from 1")
    start_second: int = Field(..., ge=0, description="When this clip begins in seconds")
    end_second: int = Field(..., ge=8, description="When this clip ends in seconds")
    duration_seconds: int = Field(8, description="Clip duration: MUST be exactly 8 seconds")
    video_prompt: str = Field(..., min_length=1, description="Complete detailed Veo prompt for this clip (150-250 words)")
    video_negative_prompt: str = Field(..., description="Negative prompt listing unwanted elements to avoid")
    continuity_note: str = Field(..., description="Continuity note for clips 2+. Describes objects, character states, environmental state. For clip 1 this will be ignored.")


class ClipsResponse(BaseModel):
    """AI-generated clip structure for video. Used as Gemini structured output schema."""
    total_duration_seconds: int = Field(..., ge=8, description="Total video duration in seconds (must be multiple of 8)")
    total_clips: int = Field(..., ge=1, description="Number of clips (total_duration_seconds / 8)")
    clips: List[ClipItem] = Field(..., description="List of clips, each exactly 8 seconds long")


# ==================== PROMPT SCHEMAS ====================


class FileAttachment(BaseModel):
    """File attachment metadata with S3 URL."""
    file_name: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="File name",
        examples=["reference.jpg"],
    )
    file_url: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="S3 URL to access the file",
        examples=["https://bucket.s3.amazonaws.com/uploads/attachments/user-id/reference.jpg"],
    )
    mime_type: str = Field(
        ...,
        description="MIME type of the file",
        examples=["image/jpeg"],
    )
    size: Optional[int] = Field(
        default=None,
        ge=0,
        description="File size in bytes",
        examples=[1024],
    )

    @field_validator("file_name")
    @classmethod
    def validate_file_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("File name cannot be empty")
        return v

    @field_validator("file_url")
    @classmethod
    def validate_file_url(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("File URL cannot be empty")
        return v

    @field_validator("mime_type")
    @classmethod
    def validate_mime_type(cls, v: str) -> str:
        from services.s3_service import ALLOWED_FILE_TYPES
        v = v.strip().lower()
        if v not in ALLOWED_FILE_TYPES:
            raise ValueError(f"Unsupported file type '{v}'. Allowed: {', '.join(ALLOWED_FILE_TYPES)}")
        return v


class QuickPromptRequest(BaseModel):
    """Request body for quick prompt generation."""
    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="User's simple idea/concept to transform into a detailed prompt",
        examples=["A cat walking on a beach at sunset"],
    )
    attachments: Optional[List[FileAttachment]] = Field(
        default=[],
        description="Optional file attachments (images/PDFs) as S3 URLs for context",
        examples=[[{"file_name": "reference.jpg", "file_url": "https://bucket.s3.amazonaws.com/uploads/attachments/user-id/reference.jpg", "mime_type": "image/jpeg", "size": 1024}]],
    )
    video_duration: int = Field(
        default=8,
        ge=8,
        le=600,
        description="Total video duration in seconds (must be multiple of 8, max 600). Only used for video prompts.",
        examples=[8, 16, 24],
    )

    @field_validator("query")
    @classmethod
    def validate_query(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Query cannot be empty")
        return v

    @field_validator("video_duration")
    @classmethod
    def validate_video_duration(cls, v: int) -> int:
        if v % 8 != 0:
            # Round up to nearest multiple of 8
            v = ((v + 7) // 8) * 8
        return v


class GeneratePromptData(BaseModel):
    """Generated prompt response data."""
    prompt_id: str = Field(..., description="Unique prompt history UUID", examples=["a1b2c3d4-5678-90ab-cdef-1234567890ab"])
    response: dict = Field(..., description="Generated prompt response. For video: structured clips JSON. For image: {content: prompt_text}")
    prompt_type: str = Field(..., description="Type of prompt generated", examples=["video"])
    video_duration: Optional[int] = Field(default=None, description="Video duration in seconds (only for video prompts)", examples=[24])
    input_tokens: int = Field(default=0, description="Input tokens used", examples=[150])
    output_tokens: int = Field(default=0, description="Output tokens used", examples=[350])


class GeneratePromptResponse(BaseResponse):
    """Response returned after generating a prompt."""
    data: GeneratePromptData = Field(..., description="Generated prompt data")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "Prompt generated successfully",
                "data": {
                    "prompt_id": "a1b2c3d4-5678-90ab-cdef-1234567890ab",
                    "response": {
                        "total_duration_seconds": 24,
                        "total_clips": 3,
                        "clips": [
                            {
                                "clip_number": 1,
                                "start_second": 0,
                                "end_second": 8,
                                "duration_seconds": 8,
                                "video_prompt": "Cinematic medium shot with slow dolly in...",
                                "video_negative_prompt": "blurry, low quality, distorted faces...",
                                "continuity_note": ""
                            }
                        ]
                    },
                    "prompt_type": "video",
                    "video_duration": 24,
                    "input_tokens": 150,
                    "output_tokens": 3500,
                },
            }
        }
    )


# ==================== UPLOAD SCHEMAS ====================


class PresignedUploadData(BaseModel):
    """Presigned upload URL response data."""
    base_url: str = Field(..., description="S3 presigned POST base URL", examples=["https://bucket.s3.amazonaws.com/"])
    fields: dict = Field(..., description="Form fields to include in the upload request")
    object_key: str = Field(..., description="S3 object key for the uploaded file", examples=["uploads/attachments/user-id/file.pdf"])
    file_url: str = Field(..., description="Full S3 URL of the uploaded file", examples=["https://bucket.s3.region.amazonaws.com/uploads/attachments/user-id/file.pdf"])


class PresignedUploadResponse(BaseResponse):
    """Response with presigned upload URL data."""
    data: PresignedUploadData = Field(..., description="Presigned upload URL data")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "Presigned upload URL generated successfully",
                "data": {
                    "base_url": "https://bucket.s3.amazonaws.com/",
                    "fields": {"key": "uploads/attachments/...", "Content-Type": "application/pdf"},
                    "object_key": "uploads/attachments/user-id/file.pdf",
                    "file_url": "https://bucket.s3.region.amazonaws.com/uploads/attachments/user-id/file.pdf",
                },
            }
        }
    )


# ==================== PROMPT HISTORY SCHEMAS ====================


class PromptHistoryItem(BaseModel):
    """Single prompt history item."""
    prompt_id: str = Field(..., description="Unique prompt UUID", examples=["a1b2c3d4-5678-90ab-cdef-1234567890ab"])
    query: str = Field(..., description="User's original query", examples=["A cat walking on a beach at sunset"])
    prompt_type: str = Field(..., description="Type of prompt generated", examples=["video"])
    video_duration: Optional[int] = Field(default=None, description="Video duration in seconds (only for video prompts)", examples=[24])
    response: dict = Field(..., description="Generated prompt response from Gemini as JSONB")
    attachments: Optional[List] = Field(default=[], description="File attachments used for context")
    input_tokens: int = Field(default=0, description="Input tokens used", examples=[150])
    output_tokens: int = Field(default=0, description="Output tokens used", examples=[350])
    created_at: Optional[str] = Field(None, description="ISO 8601 timestamp of prompt creation", examples=["2025-01-15T10:30:00"])


class PromptHistoryListResponse(BaseResponse):
    """Paginated list of user's generated prompts."""
    data: List[PromptHistoryItem] = Field(..., description="List of prompt history items")
    total: int = Field(..., description="Total number of prompts", examples=[10])
    limit: int = Field(..., description="Items per page", examples=[50])
    offset: int = Field(..., description="Number of items skipped", examples=[0])

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "Prompt history retrieved successfully",
                "data": [
                    {
                        "prompt_id": "a1b2c3d4-5678-90ab-cdef-1234567890ab",
                        "query": "A cat walking on a beach at sunset",
                        "prompt_type": "video",
                        "response": {"content": "A cinematic wide shot captures a golden retriever..."},
                        "attachments": [],
                        "input_tokens": 150,
                        "output_tokens": 350,
                        "created_at": "2025-01-15T10:30:00",
                    }
                ],
                "total": 10,
                "limit": 50,
                "offset": 0,
            }
        }
    )


class PromptHistoryDetailResponse(BaseResponse):
    """Response with single prompt history detail."""
    data: PromptHistoryItem = Field(..., description="Prompt history detail")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "Prompt retrieved successfully",
                "data": {
                    "prompt_id": "a1b2c3d4-5678-90ab-cdef-1234567890ab",
                    "query": "A cat walking on a beach at sunset",
                    "prompt_type": "video",
                    "response": {"content": "A cinematic wide shot captures a golden retriever..."},
                    "attachments": [],
                    "input_tokens": 150,
                    "output_tokens": 350,
                    "created_at": "2025-01-15T10:30:00",
                },
            }
        }
    )
