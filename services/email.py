import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import settings


async def send_email(to: str, subject: str, body: str, sender_name: str) -> bool:
    msg = MIMEMultipart()
    msg["From"] = f"{sender_name} <{settings.email_user}>"
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        await aiosmtplib.send(
            msg,
            hostname="smtp.gmail.com",
            port=587,
            start_tls=True,
            username=settings.email_user,
            password=settings.email_pass,
        )
        return True
    except Exception as e:
        print(f"Email send error: {e}")
        return False


def extract_email_from_website(website: str | None) -> str | None:
    if not website:
        return None
    try:
        from urllib.parse import urlparse
        domain = urlparse(website).netloc.replace("www.", "")
        return f"contact@{domain}"
    except Exception:
        return None
