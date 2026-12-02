"""In-app notification service and SMTP / Development Outbox email delivery."""

from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import html
import smtplib
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.system import EmailOutbox, Notification

settings = get_settings()


def render_seeds_email_html(
    recipient_name: str,
    title: str,
    body_paragraphs: list[str],
    metadata_items: list[tuple[str, str]] | None = None,
    cta_label: str = "Open SEEDS Portal",
    cta_url: str | None = None,
) -> str:
    target_url = cta_url or settings.FRONTEND_URL
    meta_rows = ""
    if metadata_items:
        rows = "".join(
            f"""
            <tr>
              <td style="padding:8px 12px;border-bottom:1px solid #E5E7EB;color:#4B5563;font-size:13px;font-weight:600;width:38%;">{html.escape(k)}</td>
              <td style="padding:8px 12px;border-bottom:1px solid #E5E7EB;color:#111827;font-size:13px;">{html.escape(v)}</td>
            </tr>
            """
            for k, v in metadata_items
        )
        meta_rows = f"""
        <table style="width:100%;border-collapse:collapse;margin:16px 0;background:#F7F9F6;border:1px solid #D1FAE5;border-radius:8px;">
          {rows}
        </table>
        """

    paragraphs_html = "".join(
        f'<p style="margin:0 0 12px 0;color:#1F2937;font-size:14px;line-height:1.6;">{html.escape(p)}</p>'
        for p in body_paragraphs
    )

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8" /></head>
<body style="margin:0;padding:0;background:#F7F9F6;font-family:'Segoe UI',Roboto,Arial,sans-serif;">
  <div style="max-width:620px;margin:24px auto;background:#FFFFFF;border:1px solid #E5E7EB;border-radius:12px;overflow:hidden;">
    <div style="background:#124734;padding:20px 24px;color:#FFFFFF;">
      <div style="font-size:12px;letter-spacing:0.08em;text-transform:uppercase;color:#A7F3D0;font-weight:700;">
        {html.escape(settings.UNIVERSITY_NAME)}
      </div>
      <div style="font-size:20px;font-weight:700;margin-top:4px;">
        SEEDS &mdash; Campus Innovation &amp; Incubation Portal
      </div>
    </div>
    <div style="padding:24px;">
      <h2 style="margin:0 0 12px 0;color:#124734;font-size:18px;">{html.escape(title)}</h2>
      <p style="margin:0 0 14px 0;color:#1F2937;font-size:14px;">Dear {html.escape(recipient_name)},</p>
      {paragraphs_html}
      {meta_rows}
      <div style="margin-top:20px;">
        <a href="{html.escape(target_url)}" style="display:inline-block;background:#16865B;color:#FFFFFF;text-decoration:none;padding:10px 18px;border-radius:8px;font-size:14px;font-weight:600;">
          {html.escape(cta_label)}
        </a>
      </div>
    </div>
    <div style="background:#F9FAFB;padding:14px 24px;border-top:1px solid #E5E7EB;color:#6B7280;font-size:12px;">
      Automated notification from SEEDS (Student Entrepreneurship and Education Development System).
    </div>
  </div>
</body>
</html>"""


def send_email_or_outbox(
    db: Session,
    recipient_email: str,
    recipient_name: str,
    subject: str,
    html_body: str,
) -> EmailOutbox:
    status_label = "OUTBOX_PREVIEW"
    err_msg = ""

    if settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
            msg["To"] = recipient_email
            msg.attach(MIMEText(html_body, "html"))

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                if settings.SMTP_USE_TLS:
                    server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.sendmail(settings.SMTP_FROM_EMAIL, [recipient_email], msg.as_string())
            status_label = "SENT_SMTP"
        except Exception as exc:
            status_label = "FAILED"
            err_msg = str(exc)

    outbox_entry = EmailOutbox(
        recipient_email=recipient_email,
        recipient_name=recipient_name,
        subject=subject,
        html_body=html_body,
        delivery_status=status_label,
        error_message=err_msg,
    )
    db.add(outbox_entry)
    return outbox_entry


def notify_user(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    notification_type: str = "INFO",
    link_url: str = "",
    email_recipient: tuple[str, str] | None = None,
    email_subject: str | None = None,
    email_metadata: list[tuple[str, str]] | None = None,
    email_cta_url: str | None = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        link_url=link_url,
    )
    db.add(notif)

    if email_recipient:
        recipient_email, recipient_name = email_recipient
        rendered = render_seeds_email_html(
            recipient_name=recipient_name,
            title=email_subject or title,
            body_paragraphs=[message],
            metadata_items=email_metadata,
            cta_url=email_cta_url or f"{settings.FRONTEND_URL}{link_url}",
        )
        send_email_or_outbox(
            db=db,
            recipient_email=recipient_email,
            recipient_name=recipient_name,
            subject=email_subject or title,
            html_body=rendered,
        )

    return notif


def format_utc_date(dt: datetime | None = None) -> str:
    d = dt or datetime.now(timezone.utc)
    return d.strftime("%d %b %Y, %H:%M UTC")
