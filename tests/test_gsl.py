"""Run with:  python -m pytest tests   (no secrets needed; the embedding model downloads once)"""
import os
import shutil
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

from src.pipelines import RAG, mail_sender  # noqa: E402

SECRETS = {
    "API_KEY": "dummy", "SUPABASE_URL": "https://dummy.supabase.co", "SUPABASE_KEY": "dummy",
    "email": {"sender_email": "sender@example.com", "sender_password": "dummy"},
}


@pytest.fixture(scope="module")
def retriever(tmp_path_factory):
    # Chroma writes to its files when opened, so test on a copy of the stored index.
    folder = tmp_path_factory.mktemp("index") / "db"
    shutil.copytree("src/database", folder, ignore=shutil.ignore_patterns("*.py", "__pycache__"))
    return RAG.RAGRetriever(RAG.EmbeddingManager(), RAG.VectorStoreManager(str(folder)))


@pytest.mark.parametrize("question,expected", [
    ("When is the hackathon?", "Day 1 (21)"),
    ("How many members can a team have?", "maximum 4 students"),
    ("Do I need coding experience?", "coding experience? A: No"),
    ("What are the prizes?", "Best Innovation Award"),
    ("Who can participate?", "Grades 1–12 may participate"),
])
def test_retrieval_finds_the_answer(retriever, question, expected):
    assert expected in "\n".join(retriever.retrieve(question, top_k=3))


def test_add_documents_stores_each_chunk_once(tmp_path):
    store = RAG.VectorStoreManager(str(tmp_path), "batch_test")
    docs = [SimpleNamespace(page_content=f"text {i}", metadata={"page": i}) for i in range(250)]
    store.add_documents(docs, [[float(i), 1.0, 0.0] for i in range(250)])
    assert store.collection.count() == 250


def test_groq_failure_gives_friendly_message():
    client = MagicMock()
    client.chat.completions.create.side_effect = RuntimeError("model decommissioned")
    fake = SimpleNamespace(retrieve=lambda **_: ["context"])
    answer = RAG.generate_output("q", fake, client)
    assert "not available" in answer and "decommissioned" not in answer


@pytest.fixture(autouse=True)
def fresh_cache():
    st.cache_resource.clear()  # otherwise one test's fake database leaks into the next


def app(kind=None):
    at = AppTest.from_file(os.path.join(ROOT, "main.py"), default_timeout=60)
    at.secrets.update(SECRETS)
    at.session_state["type"] = kind
    return at


@pytest.fixture
def smtp():
    with patch.object(mail_sender.st, "secrets", SECRETS), patch("smtplib.SMTP_SSL") as server:
        yield server.return_value.__enter__.return_value


def test_email_success_only_when_accepted(smtp):
    assert mail_sender.send_confirmation_email("a@example.com", "Asha", "Tom & {Jerry}") is True
    msg = smtp.send_message.call_args[0][0]
    assert msg["To"] == "a@example.com" and "Tom & {Jerry}" in msg.get_content()
    smtp.login.side_effect = RuntimeError("bad password")
    assert mail_sender.send_confirmation_email("a@example.com", "Asha", "T") is False


def test_every_screen_opens():
    for kind in (None, "Explore", "pay"):
        at = app(kind).run()
        assert not at.exception, (kind, at.exception)


def test_register_then_pay_then_receipt():
    db = MagicMock()
    row = {"id": 1, "team_leader_name": "Asha", "team_leader_email": "a@example.com", "team_name": "A < B"}
    db.table.return_value.insert.return_value.execute.return_value.data = [row]
    db.table.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value.data = row
    with patch("supabase.create_client", return_value=db), \
         patch("src.pipelines.mail_sender.smtplib.SMTP_SSL"):
        at = app().run()
        next(b for b in at.button if b.label == "Register !").click().run()
        size = next(t for t in at.text_input if t.label.startswith("Team Size"))
        for field in at.text_input:
            field.set_value("x")
        size.set_value("9")
        next(b for b in at.button if b.label == "Proceed further").click().run()
        assert "1 to 4" in at.error[0].value and not db.table.called
        for field in at.text_input:
            field.set_value("x")
        next(t for t in at.text_input if t.label.startswith("Team Size")).set_value("3")
        next(b for b in at.button if b.label == "Proceed further").click().run()
        assert at.session_state["type"] == "pay" and not at.exception
        at.button(key="payment_btn").click().run()
        assert not at.exception and at.get("download_button")


def test_receipt_does_not_claim_payment():
    from io import BytesIO
    from pypdf import PdfReader
    from src.screens.pay_screen import generate_receipt_reportlab
    text = PdfReader(BytesIO(generate_receipt_reportlab("A <b> & B", "a@example.com", "T"))).pages[0].extract_text()
    assert "PENDING VERIFICATION" in text and "CONFIRMED" not in text and "A <b> & B" in text


def test_unreachable_database_is_not_blamed_on_the_user():
    import httpx
    db = MagicMock()
    db.table.return_value.insert.return_value.execute.side_effect = httpx.ConnectError("no such host")
    with patch("supabase.create_client", return_value=db):
        at = app().run()
        next(b for b in at.button if b.label == "Register !").click().run()
        for field in at.text_input:
            field.set_value("2")
        next(b for b in at.button if b.label == "Proceed further").click().run()
    assert "cannot be reached" in at.error[0].value
