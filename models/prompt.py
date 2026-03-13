import uuid
import json
from typing import Optional, List, Dict, Any

from services.database import execute_query, execute_query_one, execute_command, execute_command_with_return


class PromptHistory:
    """Model for storing generated prompt history."""

    def __init__(self, **kwargs):
        self.prompt_id = kwargs.get("prompt_id")
        self.user_id = kwargs.get("user_id")
        self.query = kwargs.get("query")
        self.prompt_type = kwargs.get("prompt_type", "video")
        self.video_duration = kwargs.get("video_duration")
        self.input_tokens = kwargs.get("input_tokens", 0)
        self.output_tokens = kwargs.get("output_tokens", 0)
        self.created_at = kwargs.get("created_at")

        # Handle JSONB fields — asyncpg may return as dict or string
        response = kwargs.get("response", {})
        if isinstance(response, str):
            response = json.loads(response)
        self.response = response if isinstance(response, dict) else {}

        attachments = kwargs.get("attachments", [])
        if isinstance(attachments, str):
            attachments = json.loads(attachments)
        self.attachments = attachments if isinstance(attachments, list) else []

    # ==================== CLASS METHODS (FINDERS) ====================

    @classmethod
    async def find_by_id(cls, prompt_id: str) -> Optional["PromptHistory"]:
        """Find prompt by ID."""
        query = "SELECT * FROM prompt_history WHERE prompt_id = $1"
        result = await execute_query_one(query, uuid.UUID(prompt_id))
        return cls(**dict(result)) if result else None

    @classmethod
    async def find_by_id_and_user(cls, prompt_id: str, user_id: str) -> Optional["PromptHistory"]:
        """Find prompt by ID and user ID (ownership check)."""
        query = "SELECT * FROM prompt_history WHERE prompt_id = $1 AND user_id = $2"
        result = await execute_query_one(query, uuid.UUID(prompt_id), uuid.UUID(user_id))
        return cls(**dict(result)) if result else None

    @classmethod
    async def get_user_history(cls, user_id: str, limit: int = 50, offset: int = 0) -> List["PromptHistory"]:
        """Get prompt history for a user, ordered by most recent first."""
        query = """
            SELECT * FROM prompt_history
            WHERE user_id = $1
            ORDER BY created_at DESC
            LIMIT $2 OFFSET $3
        """
        results = await execute_query(query, uuid.UUID(user_id), limit, offset)
        return [cls(**dict(row)) for row in results]

    @classmethod
    async def count_user_history(cls, user_id: str) -> int:
        """Count total prompts for a user."""
        query = "SELECT COUNT(*) as count FROM prompt_history WHERE user_id = $1"
        result = await execute_query_one(query, uuid.UUID(user_id))
        return result["count"] if result else 0

    @classmethod
    async def create(
        cls,
        user_id: str,
        query_text: str,
        prompt_type: str,
        response: dict,
        attachments: Optional[List[dict]] = None,
        input_tokens: int = 0,
        output_tokens: int = 0,
        video_duration: Optional[int] = None,
    ) -> Optional["PromptHistory"]:
        """Create a new prompt history entry."""
        query = """
            INSERT INTO prompt_history (prompt_id, user_id, query, prompt_type, video_duration, response, attachments, input_tokens, output_tokens, created_at)
            VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7::jsonb, $8, $9, NOW())
            RETURNING *
        """
        response_json = json.dumps(response)
        attachments_json = json.dumps(attachments or [])
        result = await execute_command_with_return(
            query,
            uuid.uuid4(),
            uuid.UUID(user_id) if isinstance(user_id, str) else user_id,
            query_text,
            prompt_type,
            video_duration,
            response_json,
            attachments_json,
            input_tokens,
            output_tokens,
        )
        return cls(**dict(result)) if result else None

    # ==================== INSTANCE METHODS ====================

    async def delete(self) -> bool:
        """Delete this prompt history entry."""
        query = "DELETE FROM prompt_history WHERE prompt_id = $1"
        await execute_command(query, self.prompt_id)
        return True

    def to_dict(self) -> Dict[str, Any]:
        response = self.response
        if isinstance(response, str):
            response = json.loads(response)

        attachments = self.attachments
        if isinstance(attachments, str):
            attachments = json.loads(attachments)

        return {
            "prompt_id": str(self.prompt_id),
            "user_id": str(self.user_id),
            "query": self.query,
            "prompt_type": self.prompt_type,
            "video_duration": self.video_duration,
            "response": response,
            "attachments": attachments,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
