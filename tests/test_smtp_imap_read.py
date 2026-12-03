"""The SMTP+IMAP provider reads the inbox without marking anything read."""

from datetime import datetime
from types import SimpleNamespace

from sellbird.integrations import smtp_mail
from sellbird.integrations.smtp_mail import SmtpImapProvider, imap_date

RAW = (b"From: Jane Example <jane@example.com>\r\nSubject: Re: hello\r\n"
       b"Message-ID: <m1@example.com>\r\n\r\nSounds good.\r\n")


class FakeImap:
    calls = []

    def __init__(self, host, port):
        FakeImap.calls = []

    def login(self, user, password):
        pass

    def select(self, box):
        FakeImap.calls.append(("select", box))

    def search(self, charset, *criteria):
        FakeImap.calls.append(("search",) + criteria)
        return "OK", [b"1"]

    def fetch(self, msg_id, what):
        FakeImap.calls.append(("fetch", what))
        return "OK", [(b"1 (BODY[] {80}", RAW)]

    def logout(self):
        pass


def _provider():
    config = SimpleNamespace(persona=SimpleNamespace(name="Sam Sender", email="sam@example.org"),
                             channels=SimpleNamespace(email=SimpleNamespace(signature=None)))
    env = SimpleNamespace(smtp_host="smtp.example.org", smtp_port=587, smtp_username="sam@example.org",
                          smtp_password="x", imap_host="imap.example.org", imap_port=993,
                          imap_username="", imap_password="")
    return SmtpImapProvider(config, env)


def test_reading_peeks_and_looks_back_a_week(monkeypatch):
    monkeypatch.setattr(smtp_mail.imaplib, "IMAP4_SSL", FakeImap)
    found = _provider()._fetch_recent(50)
    assert [m.from_email for m in found] == ["jane@example.com"]
    fetches = [c for c in FakeImap.calls if c[0] == "fetch"]
    assert fetches == [("fetch", "(BODY.PEEK[])")]
    search = next(c for c in FakeImap.calls if c[0] == "search")
    assert search[1] == "SINCE" and "UNSEEN" not in search


def test_imap_dates_ignore_the_locale():
    assert imap_date(datetime(2026, 12, 3)) == "03-Dec-2026"
    assert imap_date(datetime(2027, 3, 9)) == "09-Mar-2027"
