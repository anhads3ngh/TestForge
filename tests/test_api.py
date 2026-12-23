from concurrent.futures import ThreadPoolExecutor
import pytest


def send(api, cents, ref="A"):
    return api.post("/transfers", json={"cents": cents, "reference": ref})


@pytest.mark.parametrize(
    "value",
    [0, -1, 1.5, True, "50", None, 1000001],
    ids=["zero", "negative", "fraction", "boolean", "string", "null", "above-cap"],
)
def test_invalid_amount(api, value):
    assert send(api, value).status_code == 422
    assert api.get("/balances").json() == {"checking": 10000, "savings": 0}


@pytest.mark.parametrize(
    "ref", ["", "A B", "x" * 49], ids=["empty", "space", "too-long"]
)
def test_invalid_reference(api, ref):
    assert send(api, 50, ref).status_code == 422


def test_exact_balance(api):
    assert send(api, 10000).status_code == 200
    assert api.get("/balances").json()["checking"] == 0


def test_retry_returns_receipt(api):
    assert send(api, 300).json()["replayed"] is False
    retry = send(api, 300)
    assert retry.status_code == 200
    assert retry.json() == {"reference": "A", "replayed": True}
    assert api.get("/balances").json()["savings"] == 300


def test_reused_reference_with_changed_amount(api):
    assert send(api, 300).is_success
    assert send(api, 400).status_code == 409
    assert api.get("/balances").json()["savings"] == 300


def test_concurrent_withdrawals(api):
    with ThreadPoolExecutor(2) as pool:
        results = list(
            pool.map(lambda ref: send(api, 7500, ref).status_code, ["A", "B"])
        )
    assert sorted(results) == [200, 422]
    assert api.get("/balances").json() == {"checking": 2500, "savings": 7500}
