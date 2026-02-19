"""
SQS Lambda worker — separate Lambda function that processes queue messages.
Deploy this as its own Lambda with an SQS event source mapping.

Event structure:
    {
      "Records": [
        {
          "messageId": "...",
          "body": "{\"task\": \"process_item\", \"item_id\": \"...\"}",
          ...
        }
      ]
    }
"""
import json
from typing import Any, Dict, List

from app.core.logging import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    SQS batch processor with partial failure support.
    Failed message IDs are returned so SQS can retry only them.
    """
    records: List[Dict] = event.get("Records", [])
    batch_item_failures = []

    for record in records:
        message_id = record["messageId"]
        try:
            body = json.loads(record["body"])
            task = body.get("task")
            logger.info("Processing SQS message", message_id=message_id, task=task)

            # Dispatch to the right handler
            if task == "process_item":
                _handle_process_item(body)
            elif task == "send_notification":
                _handle_send_notification(body)
            else:
                logger.warning("Unknown task type", task=task, message_id=message_id)

        except Exception as e:  # noqa: BLE001
            logger.error(
                "Failed to process SQS message",
                message_id=message_id,
                error=str(e),
                exc_info=True,
            )
            # Return this message ID for retry (SQS partial batch failure)
            batch_item_failures.append({"itemIdentifier": message_id})

    return {"batchItemFailures": batch_item_failures}


def _handle_process_item(body: Dict[str, Any]) -> None:
    """Business logic for item processing tasks."""
    item_id = body["item_id"]
    logger.info("Processing item", item_id=item_id)
    # TODO: implement actual processing logic


def _handle_send_notification(body: Dict[str, Any]) -> None:
    """Send email/push notification via SES or SNS."""
    recipient = body.get("recipient")
    message = body.get("message")
    logger.info("Sending notification", recipient=recipient)
    # TODO: implement notification logic
