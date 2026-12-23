import os, uuid, threading, time, socket
import pytest, psycopg, uvicorn, httpx
from playwright.sync_api import sync_playwright
from bank import create_app


@pytest.fixture
def sandbox():
    dsn = os.environ["DATABASE_URL"]
    schema = "tf_" + uuid.uuid4().hex
    with psycopg.connect(dsn, autocommit=True) as db:
        db.execute(f"CREATE SCHEMA {schema}")
        try:
            db.execute(f"SET search_path TO {schema}")
            yield create_app(dsn, schema, os.getenv("TF_FAULT", "clean")), db
        finally:
            db.execute(f"DROP SCHEMA {schema} CASCADE")


@pytest.fixture
def sql(sandbox):
    return sandbox[1]


@pytest.fixture
def url(sandbox):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(
            uvicorn.Config(sandbox[0], log_level="error", ws="none")
        )
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            for _ in range(500):
                if server.started:
                    break
                time.sleep(0.01)
            assert server.started
            yield f"http://127.0.0.1:{port}"
        finally:
            server.should_exit = True
            thread.join(5)


@pytest.fixture
def api(url):
    with httpx.Client(base_url=url, trust_env=False) as client:
        yield client


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        yield b
        b.close()
