import pytest

from wartungsportal import config

from .conftest import add_order, add_user, login

PDF = b"%PDF-1.7\n" + b"0" * 1024


@pytest.fixture
def order(client) -> int:
    add_user("Werk Nord", "planer")
    login(client, "Werk Nord", "planer")
    return add_order("Werk Nord", "Pumpe P1 prüfen")


def upload(client, order: int, data: bytes, content_type: str = "application/pdf"):
    return client.post(f"/orders/{order}/attachments", files={"file": ("bericht.pdf", data, content_type)})


@pytest.mark.req("KONF.6.11")
def test_accepts_a_pdf(client, order):
    assert upload(client, order, PDF).status_code == 200


@pytest.mark.req("KONF.6.11")
def test_rejects_other_file_types(client, order):
    assert upload(client, order, b"MZ\x90\x00", "application/x-msdownload").status_code == 415
    assert upload(client, order, b"MZ\x90\x00", "application/pdf").status_code == 415


@pytest.mark.req("KONF.6.11")
def test_rejects_files_over_the_limit(client, order):
    too_big = PDF + b"0" * (config.MAX_UPLOAD_BYTES - len(PDF) + 1)
    assert upload(client, order, too_big).status_code == 413


@pytest.mark.req("KONF.6.11")
def test_rejects_what_the_virus_scanner_flags(client, order):
    assert upload(client, order, PDF + b"EICAR").status_code == 422
