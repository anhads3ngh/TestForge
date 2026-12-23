import pytest


@pytest.mark.parametrize(
    "cents", [1, 99, 100, 1234], ids=["one-cent", "99-cents", "dollar", "mixed"]
)
def test_total_conserved(api, sql, cents):
    assert api.post("/transfers", json={"cents": cents, "reference": "A"}).is_success
    assert sql.execute("SELECT sum(cents) FROM wallet").fetchone()[0] == 10000
    assert sql.execute("SELECT * FROM ledger").fetchall() == [("A", cents)]


def test_rollback_after_ledger_error(api, sql):
    sql.execute("ALTER TABLE ledger ADD CHECK(cents<500)")
    assert (
        api.post("/transfers", json={"cents": 500, "reference": "A"}).status_code == 500
    )
    assert sql.execute("SELECT cents FROM wallet ORDER BY id").fetchall() == [
        (10000,),
        (0,),
    ]
    assert sql.execute("SELECT count(*) FROM ledger").fetchone() == (0,)
