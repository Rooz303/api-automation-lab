"""Shared fixtures for the unit tests.

Every test gets a brand-new, empty, fake DynamoDB table from moto,
so tests never touch real AWS (or LocalStack) and never affect each other.
"""

import os

import boto3
import pytest
from moto import mock_aws

# Fake credentials and region, set before anything creates a boto3 client.
# Even if a mock is missed, nothing can reach your real AWS account.
os.environ["AWS_ACCESS_KEY_ID"] = "testing"
os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
os.environ["AWS_SESSION_TOKEN"] = "testing"
os.environ["AWS_DEFAULT_REGION"] = "eu-west-2"
os.environ["TABLE_NAME"] = "items-test"

import app  # noqa: E402  (imported after the env vars on purpose)


@pytest.fixture
def table():
    """Start moto, create the table the handler expects, then clean up."""
    with mock_aws():
        dynamodb = boto3.resource("dynamodb")
        tbl = dynamodb.create_table(
            TableName="items-test",
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        app._table = None  # forget any table object from a previous test
        yield tbl
        app._table = None


def make_event(method, resource, body=None, item_id=None):
    """Build a minimal API Gateway event, like the ones in your quick check."""
    return {
        "httpMethod": method,
        "resource": resource,
        "pathParameters": {"id": item_id} if item_id else None,
        "body": body,
    }
