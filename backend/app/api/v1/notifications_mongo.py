"""MongoDB-native notifications and email outbox routes."""

from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.core.database import get_db
from app.core.deps import ADMIN_ROLES, get_current_user

router=APIRouter(prefix="/notifications",tags=["Notifications"])

@router.get("")
def list_notifications(db:Database=Depends(get_db),user:dict=Depends(get_current_user),unread_only:bool=False):
    q={"recipient_id":user["_id"]}
    if unread_only:q["is_read"]={"$ne":True}
    out=[]
    for n in db["notifications"].find(q).sort("created_at",-1):
        n["id"]=str(n["_id"]);n.pop("_id",None);out.append(n)
    return {"items": out}

@router.post("/{notification_id}/read")
def mark_read(notification_id:str,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    try:oid=ObjectId(notification_id)
    except Exception:raise HTTPException(404,"Notification not found")
    db["notifications"].update_one({"_id":oid,"recipient_id":user["_id"]},{"$set":{"is_read":True,"read_at":datetime.now(timezone.utc)}})
    return {"message":"Notification marked as read"}

@router.post("/read-all")
def mark_all_read(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    db["notifications"].update_many({"recipient_id":user["_id"]},{"$set":{"is_read":True,"read_at":datetime.now(timezone.utc)}})
    return {"message":"All notifications marked as read"}

@router.get("/email-outbox")
def outbox(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    if user["role_name"] not in ADMIN_ROLES:raise HTTPException(403,"Admin role required")
    out=[]
    for m in db["email_outbox"].find().sort("created_at",-1):m["id"]=str(m.pop("_id"));out.append(m)
    return out
