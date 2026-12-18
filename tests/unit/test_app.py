"""Unit tests for src/app.py, with DynamoDB mocked by moto."""

import json

import pytest

from app import lambda_handler
from conftest import make_event


def call(method, resource, body=None, item_id=None):
    """Call the handler and return (status code, parsed JSON body)."""
    if isinstance(body, dict):
        body = json.dumps(body)
    result = lambda_handler(make_event(method, resource, body, item_id), None)
    payload = json.loads(result["body"]) if result["body"] else None
    return result["statusCode"], payload


def create(**fields):
    item = {"name": "Pen", "price": 1.5, **fields}
    status, body = call("POST", "/items", item)
    assert status == 201
    return body


# ---------------------------------------------------------------- happy paths

def test_create_returns_201_with_id_and_timestamps(table):
    body = create(quantity=3)
    assert body["name"] == "Pen"
    assert body["price"] == 1.5
    assert body["quantity"] == 3
    assert body["id"]
    assert body["createdAt"] == body["updatedAt"]


def test_create_is_saved_in_dynamodb(table):
    body = create()
    saved = table.get_item(Key={"id": body["id"]})["Item"]
    assert saved["name"] == "Pen"


def test_quantity_defaults_to_zero(table):
    assert create()["quantity"] == 0


def test_list_returns_all_items(table):
    create(name="A")
    create(name="B")
    status, body = call("GET", "/items")
    assert status == 200
    assert sorted(i["name"] for i in body["items"]) == ["A", "B"]


def test_get_one_item(table):
    item = create()
    status, body = call("GET", "/items/{id}", item_id=item["id"])
    assert status == 200
    assert body == item


def test_update_replaces_fields_but_keeps_created_at(table):
    item = create()
    status, body = call("PUT", "/items/{id}", {"name": "Pencil", "price": 2}, item["id"])
    assert status == 200
    assert body["name"] == "Pencil"
    assert body["price"] == 2
    assert body["createdAt"] == item["createdAt"]


def test_delete_returns_204_then_item_is_gone(table):
    item = create()
    status, body = call("DELETE", "/items/{id}", item_id=item["id"])
    assert status == 204
    assert body is None
    status, _ = call("GET", "/items/{id}", item_id=item["id"])
    assert status == 404


# -------------------------------------------------------------- not found

@pytest.mark.parametrize("method, body", [
    ("GET", None),
    ("PUT", {"name": "X", "price": 1}),
    ("DELETE", None),
])
def test_missing_item_returns_404(table, method, body):
    status, payload = call(method, "/items/{id}", body, item_id="does-not-exist")
    assert status == 404
    assert "not found" in payload["message"]


# ------------------------------------------------------------- bad input

@pytest.mark.parametrize("body, expected_problem", [
    ({"price": 1}, "'name' is required"),
    ({"name": "", "price": 1}, "'name' must be a non-empty string"),
    ({"name": "x" * 101, "price": 1}, "'name' must be 100 characters or fewer"),
    ({"name": "Pen"}, "'price' is required"),
    ({"name": "Pen", "price": "cheap"}, "'price' must be a number"),
    ({"name": "Pen", "price": True}, "'price' must be a number"),
    ({"name": "Pen", "price": -1}, "'price' must be 0 or more"),
    ({"name": "Pen", "price": 1, "quantity": 2.5}, "'quantity' must be a whole number"),
    ({"name": "Pen", "price": 1, "quantity": -1}, "'quantity' must be 0 or more"),
    ({"name": "Pen", "price": 1, "colour": "red"}, "Unknown field(s): colour"),
])
def test_invalid_item_returns_400(table, body, expected_problem):
    status, payload = call("POST", "/items", body)
    assert status == 400
    assert expected_problem in payload["details"]


@pytest.mark.parametrize("raw_body, expected_message", [
    (None, "Request body is required"),
    ("not json", "Request body must be valid JSON"),
    ("[1, 2]", "Request body must be a JSON object"),
])
def test_bad_body_returns_400(table, raw_body, expected_message):
    status, payload = call("POST", "/items", raw_body)
    assert status == 400
    assert payload["message"] == expected_message


def test_invalid_input_writes_nothing(table):
    call("POST", "/items", {"name": ""})
    assert table.scan()["Items"] == []


# ------------------------------------------------------------- routing

def test_wrong_method_returns_405(table):
    status, _ = call("PATCH", "/items")
    assert status == 405


def test_unknown_path_returns_404(table):
    status, _ = call("GET", "/nope")
    assert status == 404


def test_unexpected_error_returns_500(table, monkeypatch):
    def boom():
        raise RuntimeError("DynamoDB is down")
    monkeypatch.setattr("app.get_table", boom)
    status, payload = call("GET", "/items")
    assert status == 500
    assert payload["message"] == "Internal server error"
