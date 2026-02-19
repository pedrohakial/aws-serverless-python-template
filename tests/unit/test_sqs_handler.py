"""
SQS worker handler unit tests (no actual AWS calls).
"""
import json

import pytest

from app.workers.sqs_handler import handler


def _make_event(records: list) -> dict:
    return {"Records": records}


def _make_record(body: dict, message_id: str = "msg-001") -> dict:
    return {
        "messageId": message_id,
        "body": json.dumps(body),
        "receiptHandle": "fake-receipt",
        "attributes": {},
        "messageAttributes": {},
        "md5OfBody": "",
        "eventSource": "aws:sqs",
        "eventSourceARN": "arn:aws:sqs:us-east-1:123456789:test-queue",
        "awsRegion": "us-east-1",
    }


@pytest.mark.unit
def test_handler_returns_empty_failures_on_success() -> None:
    event = _make_event([_make_record({"task": "process_item", "item_id": "abc-123"})])
    result = handler(event, None)
    assert result["batchItemFailures"] == []


@pytest.mark.unit
def test_handler_reports_failure_on_bad_json() -> None:
    bad_record = {
        "messageId": "bad-msg",
        "body": "not valid json{{{",
        "receiptHandle": "x",
        "attributes": {},
        "messageAttributes": {},
        "md5OfBody": "",
        "eventSource": "aws:sqs",
        "eventSourceARN": "arn:aws:sqs:us-east-1:123456789:test-queue",
        "awsRegion": "us-east-1",
    }
    event = _make_event([bad_record])
    result = handler(event, None)
    assert len(result["batchItemFailures"]) == 1
    assert result["batchItemFailures"][0]["itemIdentifier"] == "bad-msg"


@pytest.mark.unit
def test_handler_processes_empty_batch() -> None:
    result = handler(_make_event([]), None)
    assert result == {"batchItemFailures": []}


@pytest.mark.unit
def test_handler_unknown_task_does_not_fail() -> None:
    """Unknown tasks should be logged and skipped, not fail the batch."""
    event = _make_event([_make_record({"task": "unknown_task"})])
    result = handler(event, None)
    assert result["batchItemFailures"] == []
