"""Items API: one Lambda handler that routes on HTTP method + resource path.

API Gateway (REST API, created by SAM `Api` events) sends an event containing:
  - httpMethod      e.g. "GET"
  - resource        the route template, e.g. "/items/{id}"
  - pathParameters  e.g. {"id": "abc-123"}
  - body            the request body as a string (or None)
"""

import json
import logging
import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

TABLE_NAME = os.environ.get("TABLE_NAME", "items")

# Created on first use, not at import time, so unit tests can set up a
# mocked DynamoDB (moto) before the handler touches AWS.
_table = None


def get_table():
    global _table
    if _table is None:
        _table = boto3.resource("dynamodb").Table(TABLE_NAME)
    return _table


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class BadRequest(Exception):
    """Raised for invalid input; turned into a 400 response."""

    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = details or []


def _json_default(value):
    # DynamoDB returns numbers as Decimal; JSON needs int or float.
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    raise TypeError(f"Cannot serialise {type(value).__name__}")


def response(status_code, body=None):
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": "" if body is None else json.dumps(body, default=_json_default),
    }


def error(status_code, message, details=None):
    body = {"message": message}
    if details:
        body["details"] = details
    return response(status_code, body)


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_body(event):
    raw = event.get("body")
    if raw is None or raw == "":
        raise BadRequest("Request body is required")
    try:
        # parse_float=Decimal because DynamoDB does not accept Python floats
        data = json.loads(raw, parse_float=Decimal)
    except json.JSONDecodeError:
        raise BadRequest("Request body must be valid JSON")
    if not isinstance(data, dict):
        raise BadRequest("Request body must be a JSON object")
    return data


ALLOWED_FIELDS = {"name", "price", "quantity"}


def validate_item(data):
    """Check an item payload; return a clean dict or raise BadRequest."""
    problems = []

    unknown = set(data) - ALLOWED_FIELDS
    if unknown:
        problems.append(f"Unknown field(s): {', '.join(sorted(unknown))}")

    name = data.get("name")
    if name is None:
        problems.append("'name' is required")
    elif not isinstance(name, str) or not name.strip():
        problems.append("'name' must be a non-empty string")
    elif len(name) > 100:
        problems.append("'name' must be 100 characters or fewer")

    price = data.get("price")
    if price is None:
        problems.append("'price' is required")
    elif isinstance(price, bool) or not isinstance(price, (int, Decimal)):
        problems.append("'price' must be a number")
    elif price < 0:
        problems.append("'price' must be 0 or more")

    quantity = data.get("quantity", 0)
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        problems.append("'quantity' must be a whole number")
    elif quantity < 0:
        problems.append("'quantity' must be 0 or more")

    if problems:
        raise BadRequest("Validation failed", problems)

    return {"name": name.strip(), "price": price, "quantity": quantity}


def item_id_from(event):
    return (event.get("pathParameters") or {}).get("id")


# ---------------------------------------------------------------------------
# Route functions: one per endpoint
# ---------------------------------------------------------------------------

def create_item(event):
    fields = validate_item(parse_body(event))
    timestamp = now_iso()
    item = {"id": str(uuid.uuid4()), **fields, "createdAt": timestamp, "updatedAt": timestamp}
    get_table().put_item(Item=item)
    return response(201, item)


def list_items(event):
    # A scan is fine for a small lab table. Pagination comes in Stage 5.
    result = get_table().scan()
    return response(200, {"items": result.get("Items", [])})


def get_item(event):
    item_id = item_id_from(event)
    result = get_table().get_item(Key={"id": item_id})
    item = result.get("Item")
    if item is None:
        return error(404, f"Item '{item_id}' not found")
    return response(200, item)


def update_item(event):
    item_id = item_id_from(event)
    fields = validate_item(parse_body(event))
    table = get_table()

    existing = table.get_item(Key={"id": item_id}).get("Item")
    if existing is None:
        return error(404, f"Item '{item_id}' not found")

    item = {"id": item_id, **fields, "createdAt": existing["createdAt"], "updatedAt": now_iso()}
    table.put_item(Item=item)
    return response(200, item)


def delete_item(event):
    item_id = item_id_from(event)
    try:
        get_table().delete_item(
            Key={"id": item_id},
            ConditionExpression="attribute_exists(id)",
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return error(404, f"Item '{item_id}' not found")
        raise
    return response(204)


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

ROUTES = {
    ("POST", "/items"): create_item,
    ("GET", "/items"): list_items,
    ("GET", "/items/{id}"): get_item,
    ("PUT", "/items/{id}"): update_item,
    ("DELETE", "/items/{id}"): delete_item,
}

KNOWN_RESOURCES = {resource for _, resource in ROUTES}


def lambda_handler(event, context):
    method = event.get("httpMethod")
    resource = event.get("resource")
    logger.info("Request: %s %s", method, resource)

    route = ROUTES.get((method, resource))
    if route is None:
        if resource in KNOWN_RESOURCES:
            return error(405, f"Method {method} not allowed on {resource}")
        return error(404, f"No route for {method} {resource}")

    try:
        return route(event)
    except BadRequest as exc:
        return error(400, exc.message, exc.details)
    except Exception:
        logger.exception("Unhandled error")
        return error(500, "Internal server error")