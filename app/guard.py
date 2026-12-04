import re

_CONTACT = re.compile(r"(?:\+?\d[\d\s().-]{6,}\d|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|微信\s*[:：]?\s*[A-Za-z][A-Za-z0-9_-]{5,})")

class ContentRejected(Exception):
    def __init__(self, code: str):
        self.code = code

def check_contact(text: str) -> None:
    if _CONTACT.search(text):
        raise ContentRejected("CONTACT_NOT_ALLOWED")

def msg_sec_check(text: str) -> bool:
    """Local stub for the platform msgSecCheck integration; True means safe."""
    return not any(term in text.casefold() for term in ("违法内容", "危险内容", "违规词"))

def check_content(text: str) -> None:
    if not msg_sec_check(text):
        raise ContentRejected("CONTENT_RISKY")
