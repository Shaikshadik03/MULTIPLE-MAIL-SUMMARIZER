from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from backend.app.core.database import get_db
from backend.app.core.crypto import encrypt_password, decrypt_password
from backend.app.models.db_models import UserInbox
from backend.app.models.schemas import InboxCreate, InboxResponse, InboxTestRequest, TestResultResponse
from backend.app.services.imap_service import IMAPService

router = APIRouter(prefix="/inboxes", tags=["Inboxes"])

@router.post("/test", response_model=TestResultResponse)
def test_inbox_connection(req: InboxTestRequest):
    """Test IMAP SSL connection without saving credentials."""
    success, message = IMAPService.test_connection(req.email_address, req.app_password)
    return TestResultResponse(success=success, message=message)

@router.get("", response_model=List[InboxResponse])
def list_inboxes(db: Session = Depends(get_db)):
    """List all connected inboxes."""
    inboxes = db.query(UserInbox).order_by(UserInbox.created_at.desc()).all()
    return inboxes

@router.post("", response_model=InboxResponse, status_code=status.HTTP_201_CREATED)
def add_inbox(inbox_data: InboxCreate, db: Session = Depends(get_db)):
    """Validates and securely saves a new email inbox."""
    # 1. Validate connection first
    success, msg = IMAPService.test_connection(inbox_data.email_address, inbox_data.app_password)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not connect: {msg}"
        )

    # 2. Check if already exists
    existing = db.query(UserInbox).filter(UserInbox.email_address == inbox_data.email_address).first()
    if existing:
        # Update existing
        existing.account_label = inbox_data.account_label
        existing.encrypted_app_password = encrypt_password(inbox_data.app_password)
        existing.is_active = True
        existing.last_status = "Connected"
        db.commit()
        db.refresh(existing)
        return existing

    # 3. Encrypt and save
    encrypted_pwd = encrypt_password(inbox_data.app_password)
    new_inbox = UserInbox(
        account_label=inbox_data.account_label,
        email_address=inbox_data.email_address,
        encrypted_app_password=encrypted_pwd,
        is_active=True,
        last_status="Connected"
    )
    db.add(new_inbox)
    db.commit()
    db.refresh(new_inbox)
    return new_inbox

@router.delete("/{inbox_id}", status_code=status.HTTP_200_OK)
def delete_inbox(inbox_id: str, db: Session = Depends(get_db)):
    """Remove a connected inbox."""
    inbox = db.query(UserInbox).filter(UserInbox.id == inbox_id).first()
    if not inbox:
        raise HTTPException(status_code=404, detail="Inbox not found")
    db.delete(inbox)
    db.commit()
    return {"message": "Inbox deleted successfully", "id": inbox_id}

@router.patch("/{inbox_id}/toggle", response_model=InboxResponse)
def toggle_inbox(inbox_id: str, db: Session = Depends(get_db)):
    """Toggle inbox active status."""
    inbox = db.query(UserInbox).filter(UserInbox.id == inbox_id).first()
    if not inbox:
        raise HTTPException(status_code=404, detail="Inbox not found")
    inbox.is_active = not inbox.is_active
    db.commit()
    db.refresh(inbox)
    return inbox
