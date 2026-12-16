"""Shared, isolated test setup for the backend suite.

* Every test uses one in-memory SQLite database (StaticPool), recreated per test.
* A file-based database URL aborts the run, so no test can touch a real database.
* Outbound network connections other than loopback fail the test.
"""

import ipaddress
import os
import secrets
import socket
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Configure the application before any backend module is imported.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["APP_ENV"] = "test"
os.environ["SECRET_KEY"] = secrets.token_urlsafe(32)
os.environ.pop("SUBSYNC_ENABLE_GENERATOR", None)

import database  # noqa: E402
from settings import is_in_memory_sqlite  # noqa: E402

if not is_in_memory_sqlite(str(database.engine.url)):
    raise RuntimeError(
        f"Refusing to run tests against a file database: {database.engine.url}"
    )



# ── Network guard ─────────────────────────────────────────────────────────────
_real_connect = socket.socket.connect
_real_connect_ex = socket.socket.connect_ex
_real_getaddrinfo = socket.getaddrinfo
_LOCAL_HOSTNAMES = {"localhost", "testserver", ""}


def _is_local_host(host) -> bool:
    if host is None:
        return True
    host = host.decode() if isinstance(host, bytes) else str(host)
    if host in _LOCAL_HOSTNAMES:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _check_address(sock, address) -> None:
    if sock.family in (socket.AF_INET, socket.AF_INET6):
        host = address[0] if isinstance(address, tuple) else address
        if not _is_local_host(host):
            raise RuntimeError(f"Network access blocked during tests: {address!r}")


def _guarded_connect(sock, address):
    _check_address(sock, address)
    return _real_connect(sock, address)


def _guarded_connect_ex(sock, address):
    _check_address(sock, address)
    return _real_connect_ex(sock, address)


def _guarded_getaddrinfo(host, *args, **kwargs):
    if not _is_local_host(host):
        raise RuntimeError(f"DNS lookup blocked during tests: {host!r}")
    return _real_getaddrinfo(host, *args, **kwargs)


@pytest.fixture(autouse=True)
def block_external_network(monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", _guarded_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", _guarded_connect_ex)
    monkeypatch.setattr(socket, "getaddrinfo", _guarded_getaddrinfo)
    yield


# ── Database fixtures ─────────────────────────────────────────────────────────
@pytest.fixture(autouse=True)
def reset_database():
    database.Base.metadata.drop_all(database.engine)
    database.Base.metadata.create_all(database.engine)
    yield
