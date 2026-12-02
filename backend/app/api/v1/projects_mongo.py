"""MongoDB-native project lifecycle routes."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import PurePosixPath
from urllib.parse import quote
from bson import ObjectId
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pymongo.errors import DuplicateKeyError
from pymongo.database import Database

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import APPROVAL_ROLES, get_current_user, get_current_user_optional
from app.schemas.schemas import ProjectCreateRequest, ProjectUpdateRequest, ProjectReviewActionRequest, ProjectStageUpdateRequest

router = APIRouter(prefix="/projects", tags=["Projects"])

ALLOWED_ATTACHMENT_EXTENSIONS = {
    ".pdf", ".png", ".jpg", ".jpeg", ".webp", ".docx", ".txt", ".csv",
}


def next_id(db, name):
    r=db["counters"].find_one_and_update({"_id":name},{"$inc":{"seq":1}},upsert=True,return_document=True)
    return r["seq"]


def find_project(db, project_id):
    if project_id.isdecimal():
        project = db["projects"].find_one({"id": int(project_id)})
        if project:
            return project
    if ObjectId.is_valid(project_id):
        project = db["projects"].find_one({"_id": ObjectId(project_id)})
        if project:
            return project
    project = db["projects"].find_one({"id": project_id})
    if not project:
        raise HTTPException(404, "Project not found")
    return project


def public_document(value):
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, dict):
        return {
            key: public_document(item)
            for key, item in value.items()
            if key not in {"_id", "submission_key", "data"}
        }
    if isinstance(value, list):
        return [public_document(item) for item in value]
    return value


def serialize(db,p,hide=False):
    evals=list(db["partner_evaluations"].find({"project_id":p["_id"]}))
    avg=None
    if evals:
        fields=["feasibility_score","innovation_score","social_impact_score","market_potential_score","scalability_score","overall_score"]
        avg={"count":len(evals),**{f:round(sum(e.get(f,0) for e in evals)/len(evals),1) for f in fields}}
    dept=db["departments"].find_one({"id":p.get("department_id")}) or {}
    cat=db["project_categories"].find_one({"id":p.get("category_id")}) or {}
    ai=p.get("ai_summary")
    try: ai=json.loads(ai) if isinstance(ai,str) else ai
    except Exception: ai={"summary":ai}
    owner=db["users"].find_one({"_id":p.get("owner_id")}) or {}
    mentor=db["users"].find_one({"_id":p.get("mentor_id")}) if p.get("mentor_id") else None
    result=public_document(p)
    result.update({
        "id":p.get("id") or str(p["_id"]),
        "owner_id":owner.get("id"),
        "mentor_id":mentor.get("id") if mentor else None,
        "department_code":dept.get("code",""),
        "department_name":dept.get("name",""),
        "category_name":cat.get("name",""),
        "owner_name":owner.get("full_name",""),
        "mentor_name":mentor.get("full_name") if mentor else None,
        "ai_summary":ai,
        "average_evaluation":avg,
        "members":public_document(p.get("members",[])),
        "attachments":[public_document(a) for a in p.get("attachments",[]) if not (hide and a.get("is_confidential"))],
        "reviews":public_document(list(db["project_reviews"].find({"project_id":p["_id"]}).sort("created_at",-1))),
        "status_history":public_document(list(db["project_status_history"].find({"project_id":p["_id"]}).sort("created_at",-1))),
        "lab_requests":public_document(list(db["lab_requests"].find({"project_id":p["_id"]}).sort("created_at",-1))),
        "evaluations":public_document(evals),
    })
    return result


@router.get("/categories")
def list_categories(db:Database=Depends(get_db)): return list(db["project_categories"].find({}, {"_id":0}).sort("name",1))

@router.get("/public")
def list_public_projects(
    search: str | None = None,
    category_id: int | None = None,
    stage: str | None = None,
    db: Database = Depends(get_db),
    current_user: dict | None = Depends(get_current_user_optional),
):
    q = {"status": "APPROVED", "is_public_discoverable": True}
    if category_id is not None:
        q["category_id"] = category_id
    if stage:
        q["lifecycle_stage"] = stage.upper()
    if search:
        q["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"technologies_used": {"$regex": search, "$options": "i"}},
            {"reference_id": {"$regex": search, "$options": "i"}},
        ]
    docs = list(db["projects"].find(q).sort("created_at", -1))
    return [serialize(db, p, True) for p in docs]

@router.get("/mentors")
def list_faculty_mentors(current_user:dict=Depends(get_current_user),db:Database=Depends(get_db)):
    users=list(db["users"].find({"role_name":"FACULTY","is_active":True})); out=[]
    for u in users:
        prof=db["faculty_profiles"].find_one({"user_id":u["_id"]}) or {}
        if prof.get("is_available_mentor",True): out.append({"id":u["id"],"full_name":u["full_name"],"email":u["email"],"designation":prof.get("designation",""),"specialization":prof.get("specialization","")})
    return out

@router.get("")
def list_projects(db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    role=current_user["role_name"]
    q={}
    if role=="STUDENT": q={"owner_id":current_user["_id"]}
    elif role=="FACULTY": q={"$or":[{"mentor_id":current_user["_id"]},{"status":{"$in":["SUBMITTED","UNDER_REVIEW","MODIFICATION_REQUESTED"]}}]}
    elif role=="LAB_ADMIN": q={"status":{"$in":["APPROVED","SPROUT","SAPLING","HARVEST"]}}
    elif role not in {"INCUBATION_ADMIN","SUPER_ADMIN","MSME_PARTNER","NGO_PARTNER"}: q={"_id":None}
    return {"items": [serialize(db, p) for p in db["projects"].find(q).sort("created_at", -1)]}

@router.post("",status_code=201)
def create_project(payload:ProjectCreateRequest,db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    if payload.submission_key:
        existing=db["projects"].find_one({"owner_id":current_user["_id"],"submission_key":payload.submission_key})
        if existing:
            return serialize(db,existing)
    now=datetime.now(timezone.utc); pid=next_id(db,"projects")
    status="DRAFT" if payload.is_draft else "SUBMITTED"
    doc={"_id":ObjectId(),"id":pid,"reference_id":f"SEEDS-{datetime.now().year}-{pid:04d}","title":payload.title,"description":payload.description,"department_id":payload.department_id,"category_id":payload.category_id,"team_name":payload.team_name,"team_leader_name":payload.team_leader_name,"contact_email":payload.contact_email,"owner_id":current_user["_id"],"members":[m.model_dump() for m in payload.members],"problem_statement":payload.problem_statement,"proposed_solution":payload.proposed_solution,"technologies_used":payload.technologies_used,"innovation_description":payload.innovation_description,"expected_impact":payload.expected_impact,"project_objectives":payload.project_objectives,"preferred_lab_id":payload.preferred_lab_id,"required_components":payload.required_components,"expected_usage_duration":payload.expected_usage_duration,"preferred_dates":payload.preferred_dates,"additional_requirements":payload.additional_requirements,"requested_equipment":[item.model_dump() for item in payload.requested_equipment],"estimated_budget":payload.estimated_budget,"funding_requirements":payload.funding_requirements,"status":status,"faculty_review_status":"NOT_SUBMITTED" if payload.is_draft else "PENDING","lifecycle_stage":"SEED","completion_percentage":10 if payload.is_draft else 25,"is_public_discoverable":False,"is_featured":False,"share_contact_with_partners":False,"attachments":[],"created_at":now,"updated_at":now}
    if payload.submission_key:
        doc["submission_key"]=payload.submission_key
    try:
        db["projects"].insert_one(doc)
    except DuplicateKeyError:
        if not payload.submission_key:
            raise
        existing=db["projects"].find_one({"owner_id":current_user["_id"],"submission_key":payload.submission_key})
        if not existing:
            raise
        return serialize(db,existing)
    db["project_status_history"].insert_one({"_id":ObjectId(),"project_id":doc["_id"],"from_status":None,"to_status":doc["status"],"from_stage":None,"to_stage":"SEED","note":"Project created","changed_by":current_user["_id"],"created_at":now})
    db["notifications"].insert_one({"recipient_id":current_user["_id"],"title":"Project submitted","message":f"{payload.title} was saved successfully.","notification_type":"PROJECT","is_read":False,"created_at":now})
    return serialize(db,doc)

@router.get("/{project_id}")
def get_project(project_id:str,db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)): return serialize(db,find_project(db,project_id))

@router.put("/{project_id}")
def update_project(project_id:str,payload:ProjectUpdateRequest,db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    p=find_project(db,project_id)
    if p["owner_id"]!=current_user["_id"] and current_user["role_name"] not in {"INCUBATION_ADMIN","SUPER_ADMIN"}: raise HTTPException(403,"Not allowed")
    updates={k:v for k,v in payload.model_dump(exclude={"resubmit"},exclude_none=True).items()}; updates["updated_at"]=datetime.now(timezone.utc)
    if payload.resubmit: updates.update({"status":"SUBMITTED","faculty_review_status":"PENDING","completion_percentage":25})
    db["projects"].update_one({"_id":p["_id"]},{"$set":updates}); p.update(updates); return serialize(db,p)

@router.post("/{project_id}/attachments")
async def upload_attachment(
    project_id:str,
    file:UploadFile=File(...),
    file_type:str=Form(default=""),
    is_confidential:bool=Form(default=False),
    db:Database=Depends(get_db),
    current_user:dict=Depends(get_current_user),
):
    p=find_project(db,project_id)
    filename=(file.filename or "").replace("\\","/").rsplit("/",1)[-1]
    extension=PurePosixPath(filename).suffix.lower()
    if extension not in ALLOWED_ATTACHMENT_EXTENSIONS:
        raise HTTPException(400,"Unsupported attachment type. Upload PDF, PNG, JPG, WEBP, DOCX, TXT, or CSV.")
    max_bytes=get_settings().MAX_UPLOAD_SIZE_MB*1024*1024
    content=await file.read(max_bytes+1)
    if not content:
        raise HTTPException(400,"Attachment is empty.")
    if len(content)>max_bytes:
        raise HTTPException(400,f"File exceeds {get_settings().MAX_UPLOAD_SIZE_MB} MB size limit.")
    signatures={
        ".pdf":content.startswith(b"%PDF-"),
        ".png":content.startswith(b"\x89PNG\r\n\x1a\n"),
        ".jpg":content.startswith(b"\xff\xd8\xff"),
        ".jpeg":content.startswith(b"\xff\xd8\xff"),
        ".webp":len(content)>=12 and content.startswith(b"RIFF") and content[8:12]==b"WEBP",
        ".docx":content.startswith(b"PK\x03\x04"),
        ".txt":b"\x00" not in content,
        ".csv":b"\x00" not in content,
    }
    if not signatures[extension]:
        raise HTTPException(400,"The file contents do not match the selected file type.")
    digest=hashlib.sha256(content).hexdigest()
    existing=next((item for item in p.get("attachments",[]) if item.get("sha256")==digest),None)
    if existing:
        return public_document(existing)
    aid=next_id(db,"attachments")
    if file_type not in {"proposal_pdf","supporting_doc"}:
        file_type="proposal_pdf" if extension==".pdf" else "supporting_doc"
    attachment={"id":aid,"file_name":filename,"file_type":file_type,"mime_type":file.content_type or "application/octet-stream","file_size_bytes":len(content),"is_confidential":is_confidential,"sha256":digest,"data":content,"created_at":datetime.now(timezone.utc)}
    db["projects"].update_one({"_id":p["_id"]},{"$push":{"attachments":attachment},"$set":{"updated_at":datetime.now(timezone.utc)}})
    return public_document(attachment)

@router.get("/{project_id}/attachments/{attachment_id}/download")
def download_attachment(project_id:str,attachment_id:int,db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    p=find_project(db,project_id)
    a=next((x for x in p.get("attachments",[]) if x.get("id")==attachment_id),None)
    if not a: raise HTTPException(404,"Attachment not found")
    content=a.get("data",b"")
    if isinstance(content,str):
        try:
            content=bytes.fromhex(content)
        except ValueError as exc:
            raise HTTPException(500,"Stored attachment data is invalid.") from exc
    return Response(
        content=content,
        media_type=a.get("mime_type","application/octet-stream"),
        headers={"Content-Disposition":f"attachment; filename*=UTF-8''{quote(a.get('file_name','attachment'))}"},
    )

@router.post("/{project_id}/review")
def review_project(project_id:str,payload:ProjectReviewActionRequest,db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    if current_user["role_name"] not in APPROVAL_ROLES: raise HTTPException(403,"Faculty or administrator role required")
    p=find_project(db,project_id); decision=payload.decision.upper(); status_map={"APPROVED":"APPROVED","REJECTED":"REJECTED","MODIFICATION_REQUESTED":"MODIFICATION_REQUESTED","COMMENT":"UNDER_REVIEW"}; new=status_map.get(decision,"UNDER_REVIEW"); now=datetime.now(timezone.utc)
    review={"_id":ObjectId(),"project_id":p["_id"],"decision":decision,"comments":payload.comments,"rejection_reason":payload.rejection_reason,"reviewer_id":current_user["_id"],"created_at":now}
    db["project_reviews"].insert_one(review)
    set={"status":new,"faculty_review_status":new,"faculty_remarks":payload.comments,"rejection_reason":payload.rejection_reason if decision=="REJECTED" else "","updated_at":now}
    if payload.mentor_id is not None:
        mentor=db["users"].find_one({"id":payload.mentor_id}); set["mentor_id"] = mentor["_id"] if mentor else None
    if payload.is_public_discoverable is not None:set["is_public_discoverable"] = payload.is_public_discoverable
    db["projects"].update_one({"_id":p["_id"]},{"$set":set}); p.update(set)
    db["project_status_history"].insert_one({"_id":ObjectId(),"project_id":p["_id"],"from_status":p.get("status"),"to_status":new,"from_stage":p.get("lifecycle_stage"),"to_stage":p.get("lifecycle_stage"),"note":payload.comments,"changed_by":current_user["_id"],"created_at":now})
    db["notifications"].insert_one({"recipient_id":p["owner_id"],"title":"Project review updated","message":f"Review decision: {decision}","notification_type":"PROJECT","is_read":False,"created_at":now})
    return serialize(db,p)

@router.post("/{project_id}/stage")
def update_project_stage(project_id:str,payload:ProjectStageUpdateRequest,db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    p=find_project(db,project_id); now=datetime.now(timezone.utc); lifecycle={"stage":payload.lifecycle_stage}
    set={"lifecycle_stage":payload.lifecycle_stage,"updated_at":now}
    if payload.status:set["status"]=payload.status
    if payload.is_public_discoverable is not None:set["is_public_discoverable"]=payload.is_public_discoverable
    if payload.is_featured is not None:set["is_featured"]=payload.is_featured
    if payload.share_contact_with_partners is not None:set["share_contact_with_partners"]=payload.share_contact_with_partners
    db["projects"].update_one({"_id":p["_id"]},{"$set":set})
    db["project_status_history"].insert_one({"_id":ObjectId(),"project_id":p["_id"],"from_status":p.get("status"),"to_status":payload.status or p.get("status"),"from_stage":p.get("lifecycle_stage"),"to_stage":payload.lifecycle_stage,"note":payload.note,"changed_by":current_user["_id"],"created_at":now})
    p.update(set); return serialize(db,p)
