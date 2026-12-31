from email.message import EmailMessage
from smtplib import SMTP, SMTPException
from urllib.parse import urlencode

from app.config import get_settings


def deliver_reset_email(recipient: str | None, raw_token: str) -> None:
    settings = get_settings()
    if not recipient:
        raise RuntimeError("No email address for password reset")
    if not settings.smtp_host:
        raise RuntimeError("SMTP host is not configured")
    reset_url = f"{settings.password_reset_base_url}?{urlencode({'token': raw_token})}"
    message = EmailMessage()
    message["Subject"] = "ASR ATLAS password reset"
    message["From"] = settings.smtp_from
    message["To"] = recipient
    message.set_content(
        "A password reset was requested for your ASR ATLAS account.\n\n"
        f"Use this link within {settings.password_reset_minutes} minutes:\n{reset_url}\n\n"
        "If you did not request this, ignore this email."
    )
    try:
        with SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            smtp.starttls()
            if settings.smtp_username and settings.smtp_password:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)
    except SMTPException as exc:
        raise RuntimeError("Password reset email delivery failed") from exc
