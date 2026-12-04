"""SMTP delivery (Gmail/Outlook/Yahoo/custom) and strict single-recipient validation."""

import re
import smtplib
import ssl
from email.message import EmailMessage

from twenty import settings

ONE_ADDRESS = re.compile(r"[^@\s,;<>\"]+@[^@\s,;<>\"]+\.[A-Za-z]{2,}")


class MailError(Exception):
    """Raised when recipient validation or SMTP email dispatch fails."""


def setting(name: str) -> str:
    """Read a trimmed setting from env or settings.json."""
    return settings.optional_setting(name)


def check_address(address: str) -> str:
    """Validate strictly one recipient address so headers cannot inject extra recipients."""
    address = (address or "").strip()
    if not ONE_ADDRESS.fullmatch(address):
        raise MailError(f"'{address}' is not a single e-mail address.")
    return address


def _resolve_smtp_settings(
    sender: str | None = None,
    password: str | None = None,
    smtp_host: str | None = None,
    smtp_port: int | None = None,
) -> tuple[str, str, str, int]:
    user = (sender if sender is not None else setting("SMTP_EMAIL") or setting("GMAIL_ADDRESS")).strip()
    raw_pw = (
        password
        if password is not None
        else setting("SMTP_PASSWORD") or setting("GMAIL_APP_PASSWORD")
    )
    app_pw = raw_pw.replace(" ", "").strip()

    inferred_host, inferred_port = settings.infer_smtp_config(user)
    host = (smtp_host if smtp_host is not None else setting("SMTP_HOST")).strip() or inferred_host
    if smtp_port is not None:
        port = int(smtp_port)
    else:
        raw_port = setting("SMTP_PORT")
        try:
            port = int(raw_port) if raw_port else inferred_port
        except ValueError:
            port = inferred_port
    return user, app_pw, host, port


def is_email_configured() -> bool:
    """Return True when sender address, app password, and SMTP host are configured."""
    user, app_pw, host, _ = _resolve_smtp_settings()
    return bool(user and app_pw and host)


def send_email(
    to: str,
    subject: str,
    body: str,
    *,
    sender: str | None = None,
    password: str | None = None,
    smtp_host: str | None = None,
    smtp_port: int | None = None,
) -> str:
    """Send one plain-text email over SMTP SSL/STARTTLS and return a factual status note."""
    recipient = check_address(to)
    user, app_pw, host, port = _resolve_smtp_settings(
        sender=sender, password=password, smtp_host=smtp_host, smtp_port=smtp_port
    )
    if not user or not app_pw:
        raise MailError("Email sender and app password are not configured.")
    if not host:
        raise MailError("SMTP server host is not configured for this email provider.")

    message = EmailMessage()
    message["From"] = user
    message["To"] = recipient
    message["Subject"] = " ".join(subject.split())
    message.set_content(body)
    try:
        ctx = ssl.create_default_context()
        if port == 465:
            with smtplib.SMTP_SSL(host, port, context=ctx, timeout=20) as server:
                server.login(user, app_pw)
                server.send_message(message)
        else:
            with smtplib.SMTP(host, port, timeout=20) as server:
                server.ehlo()
                server.starttls(context=ctx)
                server.ehlo()
                server.login(user, app_pw)
                server.send_message(message)
    except smtplib.SMTPAuthenticationError:
        raise MailError(
            "SMTP refused the sign-in. Use an app password, not your normal email password."
        ) from None
    except (smtplib.SMTPException, OSError) as error:
        raise MailError(
            f"Mail server did not accept the e-mail ({type(error).__name__})."
        ) from None
    return f"Mail server accepted the e-mail for {recipient}."


def send_test_email(
    email_address: str,
    app_password: str,
    smtp_host: str = "",
    smtp_port: int | None = None,
) -> str:
    """Send a brief verification email to confirm SMTP settings work before saving."""
    sender = check_address(email_address)
    if not (app_password or "").strip():
        raise MailError("Enter your email app password to send a test email.")
    return send_email(
        sender,
        "Chronicles of Tindirin — Email Verification Test",
        (
            "Success! Your SMTP settings work with Chronicles of Tindirin.\n"
            "Forgot-password recovery codes will be sent from this address."
        ),
        sender=sender,
        password=app_password,
        smtp_host=smtp_host or None,
        smtp_port=smtp_port,
    )
