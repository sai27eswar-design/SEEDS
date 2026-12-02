"""MongoDB-native partner discovery, evaluation, collaboration, mentorship and messaging routes."""

from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.core.database import get_db
from app.core.deps import PARTNER_ROLES, get_current_user
from app.schemas.schemas import PartnerEvaluationCreate, CollaborationRequestCreate, CollaborationStatusUpdate, MentorshipRequestCreate, MessageCreate

router=APIRouter(prefix="/partners",tags=["Partners"])
def next_id(db,name):r=db["counters"].find_one_and_update({"_id":name},{"$inc":{"seq":1}},upsert=True,return_document=True);return r["seq"]
def project_by_id(db,v):
    try:q={"$or":[{"id":int(v)},{"_id":ObjectId(v)}]}
    except Exception:q={"id":v}
    return db["projects"].find_one(q)

@router.get("/saved")
def saved(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    u=db["users"].find_one({"_id":user["_id"]}); ids=u.get("saved_project_ids",[]) if u else []
    return [p for p in db["projects"].find({"_id":{"$in":ids}})]

@router.post("/saved/{project_id}")
def toggle_saved(project_id:str,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    p=project_by_id(db,project_id)
    if not p:raise HTTPException(404,"Project not found")
    u=db["users"].find_one({"_id":user["_id"]});saved=list(u.get("saved_project_ids",[]))
    if p["_id"] in saved:saved.remove(p["_id"]);is_saved=False
    else:saved.append(p["_id"]);is_saved=True
    db["users"].update_one({"_id":user["_id"]},{"$set":{"saved_project_ids":saved}})
    return {"saved":is_saved}

@router.get("/evaluations")
def evaluations(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    q={} if user["role_name"] not in PARTNER_ROLES else {"partner_id":user["_id"]}
    return list(db["partner_evaluations"].find(q).sort("created_at",-1))

@router.post("/projects/{project_id}/evaluate",status_code=201)
def evaluate(project_id:str,payload:PartnerEvaluationCreate,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    if user["role_name"] not in PARTNER_ROLES:raise HTTPException(403,"Partner role required")
    p=project_by_id(db,project_id)
    if not p or p.get("status") not in {"APPROVED","SAPLING","HARVEST"}:raise HTTPException(400,"Only approved prototypes can be evaluated")
    now=datetime.now(timezone.utc);overall=round(sum([payload.feasibility_score,payload.innovation_score,payload.social_impact_score,payload.market_potential_score,payload.scalability_score])/5,2)
    doc={"_id":ObjectId(),"project_id":p["_id"],"partner_id":user["_id"],"feasibility_score":payload.feasibility_score,"innovation_score":payload.innovation_score,"social_impact_score":payload.social_impact_score,"market_potential_score":payload.market_potential_score,"scalability_score":payload.scalability_score,"overall_score":overall,"technical_feedback":payload.technical_feedback,"suggested_improvements":payload.suggested_improvements,"deployment_interest":payload.deployment_interest,"created_at":now,"updated_at":now}
    db["partner_evaluations"].replace_one({"project_id":p["_id"],"partner_id":user["_id"]},doc,upsert=True)
    return doc

@router.get("/collaborations")
def collaborations(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    q={"partner_id":user["_id"]} if user["role_name"] in PARTNER_ROLES else {"student_id":user["_id"]} if user["role_name"]=="STUDENT" else {}
    return list(db["collaboration_requests"].find(q).sort("created_at",-1))

@router.post("/collaborations",status_code=201)
def create_collaboration(payload:CollaborationRequestCreate,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    p=project_by_id(db,payload.project_id)
    if not p:raise HTTPException(404,"Project not found")
    now=datetime.now(timezone.utc);doc={"_id":ObjectId(),"id":next_id(db,"collaborations"),"project_id":p["_id"],"student_id":p["owner_id"],"partner_id":user["_id"],"collaboration_type":payload.collaboration_type,"proposal_message":payload.proposal_message,"proposed_support":payload.proposed_support,"status":"PENDING","created_at":now,"updated_at":now}
    db["collaboration_requests"].insert_one(doc);db["notifications"].insert_one({"recipient_id":p["owner_id"],"title":"New collaboration request","message":"A partner is interested in collaborating.","notification_type":"PARTNER","is_read":False,"created_at":now})
    return doc

@router.put("/collaborations/{collab_id}")
def update_collaboration(collab_id:str,payload:CollaborationStatusUpdate,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    try:c=db["collaboration_requests"].find_one({"$or":[{"_id":ObjectId(collab_id)},{"id":int(collab_id)}]})
    except Exception:c=db["collaboration_requests"].find_one({"id":collab_id})
    if not c:raise HTTPException(404,"Collaboration request not found")
    db["collaboration_requests"].update_one({"_id":c["_id"]},{"$set":{"status":payload.status.upper(),"response_note":payload.response_note,"updated_at":datetime.now(timezone.utc)}});c.update({"status":payload.status.upper(),"response_note":payload.response_note});return c

@router.get("/mentorship")
def mentorship(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    q={"$or":[{"requester_id":user["_id"]},{"mentor_id":user["_id"]}]};return list(db["mentorship_requests"].find(q).sort("created_at",-1))

@router.post("/mentorship",status_code=201)
def create_mentorship(payload:MentorshipRequestCreate,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    p=project_by_id(db,payload.project_id)
    if not p:raise HTTPException(404,"Project not found")
    mentor=None
    if payload.mentor_id:
        try:mentor=db["users"].find_one({"id":int(payload.mentor_id)})
        except Exception:mentor=None
    now=datetime.now(timezone.utc);doc={"_id":ObjectId(),"project_id":p["_id"],"requester_id":user["_id"],"mentor_id":mentor["_id"] if mentor else payload.mentor_id,"topic":payload.topic,"message":payload.message,"status":"PENDING","created_at":now,"updated_at":now}
    db["mentorship_requests"].insert_one(doc);return doc

@router.get("/messages")
def messages(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    return list(db["messages"].find({"$or":[{"sender_id":user["_id"]},{"recipient_id":user["_id"]}]}).sort("created_at",-1))

@router.post("/messages",status_code=201)
def send_message(payload:MessageCreate,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    recipient=db["users"].find_one({"id":payload.recipient_id})
    if not recipient:raise HTTPException(404,"Recipient not found")
    now=datetime.now(timezone.utc);project=None
    if payload.project_id:project=project_by_id(db,payload.project_id)
    doc={"_id":ObjectId(),"project_id":project["_id"] if project else None,"sender_id":user["_id"],"recipient_id":recipient["_id"],"subject":payload.subject,"body":payload.body,"created_at":now}
    db["messages"].insert_one(doc);return doc
