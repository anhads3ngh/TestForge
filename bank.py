"""Disposable transfer simulator. All amounts are integer cents."""

from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, ConfigDict
import psycopg


class Transfer(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    cents: int = Field(gt=0, le=1000000)
    reference: str = Field(pattern=r"^[a-zA-Z0-9-]{1,48}$")


def create_app(dsn, schema, fault="clean"):
    app = FastAPI(title="TestForge sandbox")

    def connect():
        return psycopg.connect(dsn, options=f"-c search_path={schema}")

    with connect() as db:
        db.execute(
            "CREATE TABLE wallet(id int PRIMARY KEY, cents int NOT NULL CHECK(cents>=0))"
        )
        db.execute("INSERT INTO wallet VALUES(1,10000),(2,0)")
        db.execute(
            "CREATE TABLE ledger(reference text PRIMARY KEY, cents int NOT NULL CHECK(cents>0))"
        )

    @app.get("/")
    def form():
        return FileResponse(Path(__file__).with_name("transfer.html"))

    @app.get("/balances")
    def balances():
        with connect() as db:
            a, b = db.execute("SELECT cents FROM wallet ORDER BY id").fetchall()
            return {"checking": a[0], "savings": b[0]}

    @app.post("/transfers")
    def transfer(tx: Transfer):
        with connect() as db:
            # Lock in a stable order before checking retries and available funds.
            available = db.execute(
                "SELECT cents FROM wallet ORDER BY id FOR UPDATE"
            ).fetchone()[0]
            previous = db.execute(
                "SELECT cents FROM ledger WHERE reference=%s", (tx.reference,)
            ).fetchone()
            if previous:
                if previous[0] != tx.cents or fault == "retry":
                    raise HTTPException(409, "Reference conflict")
                return {"reference": tx.reference, "replayed": True}
            if tx.cents > available or (fault == "limit" and tx.cents == available):
                raise HTTPException(422, "Insufficient funds")
            db.execute("UPDATE wallet SET cents=cents-%s WHERE id=1", (tx.cents,))
            credit = tx.cents - int(fault == "rounding" and tx.cents % 100 != 0)
            db.execute("UPDATE wallet SET cents=cents+%s WHERE id=2", (credit,))
            db.execute("INSERT INTO ledger VALUES (%s,%s)", (tx.reference, tx.cents))
            return {"reference": tx.reference, "replayed": False}

    return app
