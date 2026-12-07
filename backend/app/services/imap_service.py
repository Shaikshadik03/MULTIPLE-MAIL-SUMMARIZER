import imaplib
import email
from email.header import decode_header
import re
import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)

# Patterns that signal automated junk, OTPs, or marketing noise
NOISE_SUBJECT_PATTERNS = [
    r"\botp\b",
    r"verification code",
    r"security code",
    r"one-time password",
    r"confirm your email",
    r"login alert",
    r"new login from",
    r"password reset",
    r"your statement is ready",
    r"sale",
    r"discount",
    r"off on your next",
    r"newsletter",
    r"unsubscribed?",
    r"digest",
    r"weekly roundup",
    r"don't miss out",
    r"promotions?",
    r"order confirmed",
    r"shipped",
    r"delivered",
]

NOISE_BODY_PATTERNS = [
    r"unsubscribe from this list",
    r"you are receiving this email because",
    r"view in browser",
    r"manage preferences",
    r"click here to unsubscribe",
    r"do not reply to this email",
]

def clean_header_text(raw_text: str) -> str:
    """Decodes MIME encoded header strings (e.g. =?UTF-8?B?...?=)."""
    if not raw_text:
        return ""
    try:
        decoded_parts = decode_header(raw_text)
        result = []
        for text, encoding in decoded_parts:
            if isinstance(text, bytes):
                result.append(text.decode(encoding or "utf-8", errors="replace"))
            else:
                result.append(str(text))
        return "".join(result)
    except Exception:
        return str(raw_text)

def clean_html_body(html_content: str) -> str:
    """Strips HTML tags, script, style, and converts to compact readable plain text."""
    try:
        soup = BeautifulSoup(html_content, "html.parser")
        for tag in soup(["script", "style", "head", "title", "meta", "[document]"]):
            tag.extract()
        text = soup.get_text(separator="\n")
        # Collapse multiple empty lines
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "\n".join(lines)
    except Exception:
        return html_content

def is_noise_email(subject: str, sender: str, body: str) -> Tuple[bool, str]:
    """Heuristic check to detect OTPs, promotional flyers, and automated junk."""
    combined = f"{subject} {sender}".lower()
    
    # Check subject/sender patterns
    for pat in NOISE_SUBJECT_PATTERNS:
        if re.search(pat, combined, re.IGNORECASE):
            return True, f"Matched subject noise pattern: {pat}"
            
    # Check body noise patterns if body is predominantly an automated newsletter
    body_lower = body[:1000].lower()
    for pat in NOISE_BODY_PATTERNS:
        if re.search(pat, body_lower, re.IGNORECASE):
            # Check if it has hallmarks of marketing
            if any(term in combined for term in ["newsletter", "updates", "promo", "store", "deals"]):
                return True, f"Matched body noise pattern: {pat}"

    return False, "Legitimate"

class IMAPService:
    @staticmethod
    def test_connection(email_address: str, app_password: str, host: str = "imap.gmail.com", port: int = 993) -> Tuple[bool, str]:
        """Synchronously tests IMAP SSL login."""
        clean_pwd = app_password.replace(" ", "").strip()
        try:
            mail = imaplib.IMAP4_SSL(host, port)
            mail.login(email_address, clean_pwd)
            mail.select("INBOX", readonly=True)
            mail.logout()
            return True, "Successfully connected to inbox!"
        except imaplib.IMAP4.error as e:
            err_msg = str(e)
            if "AUTHENTICATIONFAILED" in err_msg or "Invalid credentials" in err_msg:
                return False, "Authentication failed. Please verify 2-Step Verification is ON and the 16-letter App Password is correct."
            return False, f"IMAP authentication error: {err_msg}"
        except Exception as e:
            return False, f"Connection failed: {str(e)}"

    @staticmethod
    def fetch_inbox_emails(
        email_address: str,
        app_password: str,
        account_label: str,
        hours_back: int = 24,
        host: str = "imap.gmail.com",
        port: int = 993
    ) -> List[Dict[str, Any]]:
        """Connects to IMAP, searches recent emails, filters noise, and returns clean email records."""
        clean_pwd = app_password.replace(" ", "").strip()
        results = []

        try:
            mail = imaplib.IMAP4_SSL(host, port)
            mail.login(email_address, clean_pwd)
            mail.select("INBOX", readonly=True)

            # Search date criteria (e.g. SINCE 14-Sep-2026)
            since_date = (datetime.now() - timedelta(hours=hours_back)).strftime("%d-%b-%Y")
            status, messages = mail.search(None, f'(SINCE "{since_date}")')

            if status != "OK" or not messages or not messages[0]:
                mail.logout()
                return results

            msg_ids = messages[0].split()
            # Scan newest emails first, capped at 30 per inbox per scan to maintain high performance
            msg_ids = msg_ids[-30:]

            for msg_id in reversed(msg_ids):
                try:
                    res, data = mail.fetch(msg_id, "(RFC822)")
                    if res != "OK" or not data or not data[0]:
                        continue

                    raw_email = data[0][1]
                    msg = email.message_from_bytes(raw_email)

                    subject = clean_header_text(msg.get("Subject", "(No Subject)"))
                    sender = clean_header_text(msg.get("From", "Unknown Sender"))
                    date_str = msg.get("Date", "")

                    # Extract body (plain text preferred, fallback to cleaned HTML)
                    body_text = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            content_type = part.get_content_type()
                            content_disp = str(part.get("Content-Disposition", ""))
                            if "attachment" in content_disp:
                                continue
                            if content_type == "text/plain":
                                payload = part.get_payload(decode=True)
                                if payload:
                                    body_text = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
                                    break
                            elif content_type == "text/html" and not body_text:
                                payload = part.get_payload(decode=True)
                                if payload:
                                    raw_html = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
                                    body_text = clean_html_body(raw_html)
                    else:
                        payload = msg.get_payload(decode=True)
                        if payload:
                            decoded = payload.decode(msg.get_content_charset() or "utf-8", errors="replace")
                            if msg.get_content_type() == "text/html":
                                body_text = clean_html_body(decoded)
                            else:
                                body_text = decoded

                    # Limit body length for LLM processing
                    clean_body = body_text.strip()[:1500]

                    # Noise filtering
                    is_noise, reason = is_noise_email(subject, sender, clean_body)
                    if is_noise:
                        continue

                    results.append({
                        "account_label": account_label,
                        "inbox_email": email_address,
                        "sender": sender,
                        "subject": subject,
                        "date": date_str,
                        "snippet": clean_body[:250].replace("\n", " "),
                        "full_content": clean_body,
                    })

                except Exception as ex:
                    logger.warning(f"Error parsing message in {email_address}: {ex}")
                    continue

            mail.logout()
        except Exception as e:
            logger.error(f"Error connecting to {email_address}: {e}")
            raise e

        return results

    @classmethod
    async def fetch_all_inboxes_async(cls, inboxes: List[Dict[str, Any]], hours_back: int = 24) -> Tuple[List[Dict[str, Any]], int, Dict[str, str]]:
        """Concurrently scans all inboxes in thread pool."""
        tasks = []
        statuses = {}

        async def scan_single(inbox: Dict[str, Any]):
            email_addr = inbox["email_address"]
            pwd = inbox["app_password"]
            label = inbox["account_label"]
            try:
                emails = await asyncio.to_thread(
                    cls.fetch_inbox_emails,
                    email_addr,
                    pwd,
                    label,
                    hours_back
                )
                statuses[inbox["id"]] = f"Scanned: {len(emails)} actionable emails"
                return emails
            except Exception as e:
                statuses[inbox["id"]] = f"Scan error: {str(e)[:50]}"
                return []

        results_list = await asyncio.gather(*(scan_single(inbox) for inbox in inboxes))
        
        all_emails = []
        for batch in results_list:
            all_emails.extend(batch)

        return all_emails, len(all_emails), statuses
