"""The test suite itself must never reach a real database or the network.

The legacy database checks compare paths only; no database file is opened.
"""

import re
import socket
from pathlib import Path

import pytest

import database
import seed
from settings import (
    BACKEND_DIR,
    LEGACY_DATABASE_PATHS,
    REPO_ROOT,
    is_in_memory_sqlite,
    prepare_database_location,
)


def test_suite_uses_in_memory_sqlite():
    assert is_in_memory_sqlite(str(database.engine.url))


def test_external_network_connections_are_blocked():
    with pytest.raises(RuntimeError, match="blocked"):
        socket.create_connection(("192.0.2.1", 443), timeout=1)


def test_connect_ex_to_external_address_is_blocked():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        with pytest.raises(RuntimeError, match="blocked"):
            sock.connect_ex(("192.0.2.1", 443))


def test_both_legacy_locations_are_covered():
    assert {p.resolve() for p in LEGACY_DATABASE_PATHS} == {
        (BACKEND_DIR / "subsync.db").resolve(),
        (REPO_ROOT / "subsync.db").resolve(),
    }


@pytest.mark.parametrize("legacy", LEGACY_DATABASE_PATHS, ids=["backend", "repo-root"])
def test_absolute_legacy_urls_are_refused(legacy):
    for url in (
        f"sqlite:///{legacy}",
        f"sqlite:///{str(legacy).upper()}",
        f"sqlite:///{legacy}?mode=ro",
        f"sqlite:///file:{legacy}?uri=true",
    ):
        with pytest.raises(RuntimeError, match="Refusing"):
            prepare_database_location(url)


@pytest.mark.parametrize("start_dir", [BACKEND_DIR, REPO_ROOT], ids=["backend", "repo-root"])
def test_old_relative_url_is_refused_from_either_start_directory(monkeypatch, start_dir):
    monkeypatch.chdir(start_dir)
    with pytest.raises(RuntimeError, match="Refusing"):
        prepare_database_location("sqlite:///./subsync.db")


def test_seed_categories_match_frontend_categories():
    source = (REPO_ROOT / "frontend" / "src" / "types" / "subscription.ts").read_text()
    block = re.search(r"CATEGORIES = \[(.*?)\]", source, re.S).group(1)
    categories = set(re.findall(r'"([^"]+)"', block))
    assert {row[2] for row in seed.DEMO_SUBSCRIPTIONS} <= categories
