"""In-app notifications and Development Email Outbox endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import STAFF_ROLES, get_current_user
from app.models.system import EmailOutbox, Notification
from app.models.users import User

router = APIRouter(prefix="/notifications", tags=["Notifications & Email Outbox"])


@router.get("", summary="List current user's notifications")
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    unread_count = db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read == False).count()
    return {
        "unread_count": unread_count,
        "items": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "notification_type": n.notification_type,
                "link_url": n.link_url,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
    }


@router.post("/{notification_id}/read", summary="Mark notification as read")
def mark_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == current_user.id).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.is_read = True
    db.commit()
    return {"ok": True}


@router.post("/read-all", summary="Mark all notifications as read")
def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read == False).update({"is_read": True})
    db.commit()
    return {"ok": True}


@router.get("/email-outbox", summary="Inspect development email outbox (or SMTP delivery log)")
def list_email_outbox(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(EmailOutbox)
    if current_user.role.name not in STAFF_ROLES:
        q = q.filter(EmailOutbox.recipient_email == current_user.email)
    emails = q.order_by(EmailOutbox.created_at.desc()).limit(40).all()
    return [
        {
            "id": e.id,
            "recipient_email": e.recipient_email,
            "recipient_name": e.recipient_name,
            "subject": e.subject,
            "html_body": e.html_body,
            "delivery_status": e.delivery_status,
            "error_message": e.error_message,
            "created_at": e.created_at.isoformat(),
        }
        for e in emails
    ]
