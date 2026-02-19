"""
SQS service: send messages to a queue for async processing.
"""
import json
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import ClientError

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class SQSService:
    def __init__(self, queue_url: Optional[str] = None) -> None:
        self._client = boto3.client("sqs", region_name=settings.AWS_REGION)
        self._queue_url = queue_url or settings.SQS_QUEUE_URL

    def send_message(
        self,
        body: Dict[str, Any],
        message_group_id: Optional[str] = None,
        delay_seconds: int = 0,
    ) -> str:
        """Send a JSON-serializable message to SQS. Returns message ID."""
        params: Dict[str, Any] = {
            "QueueUrl": self._queue_url,
            "MessageBody": json.dumps(body),
            "DelaySeconds": delay_seconds,
        }
        # FIFO queues require MessageGroupId
        if message_group_id:
            params["MessageGroupId"] = message_group_id

        try:
            response = self._client.send_message(**params)
            message_id = response["MessageId"]
            logger.info("SQS message sent", message_id=message_id, queue=self._queue_url)
            return message_id
        except ClientError as e:
            logger.error("Failed to send SQS message", error=str(e))
            raise
