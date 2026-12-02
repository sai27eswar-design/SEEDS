"""MongoDB-native administration, analytics and export routes."""

from datetime import datetime, timezone
from io import BytesIO, StringIO
import csv
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pymongo.database import Database
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.core.database import get_db
from app.core.deps import ADMIN_ROLES, get_current_user
from app.core.config import get_settings
from app.schemas.schemas import DepartmentCreate

router=APIRouter(prefix="/admin",tags=["Admin"])
settings=get_settings()

def require_admin(user):
    if user["role_name"] not in ADMIN_ROLES:raise HTTPException(403,"Admin role required")

@router.get("/analytics")
def analytics(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    require_admin(user)
    projects=list(db["projects"].find())
    statuses={}
    for p in projects:statuses[p.get("status","UNKNOWN")]=statuses.get(p.get("status","UNKNOWN"),0)+1
    return {"total_users":db["users"].count_documents({}),"total_projects":len(projects),"projects_by_status":statuses,"total_laboratories":db["laboratories"].count_documents({}),"equipment_units":sum(db["equipment"].aggregate([{"$group":{"_id":None,"total":{"$sum":"$total_quantity"}}}])) if False else sum(e.get("total_quantity",0) for e in db["equipment"].find()),"pending_partner_accounts":db["users"].count_documents({"role_name":{"$in":["MSME_PARTNER","NGO_PARTNER"]},"approval_status":"pending"}),"collaboration_requests":db["collaboration_requests"].count_documents({})}

@router.get("/users")
def users(db:Database=Depends(get_db),user:dict=Depends(get_current_user),status_filter:str|None=None):
    require_admin(user);q={}
    if status_filter:q["approval_status"]=status_filter
    out=[]
    for u in db["users"].find(q).sort("created_at",-1):
        dept=db["departments"].find_one({"id":u.get("department_id")}) or {}
        out.append({"id":u["id"],"email":u["email"],"full_name":u["full_name"],"phone":u.get("phone",""),"role_name":u["role_name"],"role_display":u.get("role_display",""),"department_id":u.get("department_id"),"department_code":dept.get("code"),"department_name":dept.get("name"),"is_active":u.get("is_active",True),"approval_status":u.get("approval_status","approved"),"is_demo_account":u.get("is_demo_account",False),"created_at":u.get("created_at")})
    return out

@router.post("/users/{user_id}/approve")
def approve_user(user_id:int,action:str="approve",db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    require_admin(user);u=db["users"].find_one({"id":user_id})
    if not u:raise HTTPException(404,"User not found")
    status_value="approved" if action.lower()=="approve" else "rejected"
    db["users"].update_one({"_id":u["_id"]},{"$set":{"approval_status":status_value,"updated_at":datetime.now(timezone.utc)}})
    return {"message":f"Partner account {status_value}"}

@router.post("/users/{user_id}/toggle-active")
def toggle_user(user_id:int,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    require_admin(user);u=db["users"].find_one({"id":user_id})
    if not u:raise HTTPException(404,"User not found")
    active=not u.get("is_active",True);db["users"].update_one({"_id":u["_id"]},{"$set":{"is_active":active,"updated_at":datetime.now(timezone.utc)}})
    return {"message":"User activation changed","is_active":active}

@router.get("/departments")
def departments(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    return [{"id":d["id"],"code":d["code"],"name":d["name"],"head_name":d.get("head_name",""),"building":d.get("building",""),"is_active":d.get("is_active",True)} for d in db["departments"].find().sort("code",1)]

@router.post("/departments",status_code=201)
def create_department(payload:DepartmentCreate,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    require_admin(user)
    if db["departments"].find_one({"code":payload.code.upper()}):raise HTTPException(400,"Department code already exists")
    r=db["counters"].find_one_and_update({"_id":"departments"},{"$inc":{"seq":1}},upsert=True,return_document=True)
    doc={"id":r["seq"],"code":payload.code.upper(),"name":payload.name,"head_name":payload.head_name,"building":payload.building,"is_active":True,"created_at":datetime.now(timezone.utc),"updated_at":datetime.now(timezone.utc)}
    db["departments"].insert_one(doc);doc.pop("_id",None);return doc

@router.get("/audit-logs")
def audit_logs(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    require_admin(user);out=[]
    for l in db["audit_logs"].find().sort("created_at",-1).limit(500):l["id"]=str(l.pop("_id"));out.append(l)
    return out

@router.get("/settings")
def settings_route(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    require_admin(user)
    return {"gemini_configured":bool(settings.GEMINI_API_KEY),"gemini_model":settings.GEMINI_MODEL,"smtp_configured":bool(settings.SMTP_HOST and settings.SMTP_USER),"require_institutional_email":settings.REQUIRE_INSTITUTIONAL_EMAIL}

@router.put("/settings")
def update_settings(payload:dict,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    require_admin(user)
    if "require_institutional_email" in payload:db["system_settings"].update_one({"key":"require_institutional_email"},{"$set":{"value":str(payload["require_institutional_email"]).lower()}},upsert=True)
    return {"message":"Settings updated"}

@router.get("/export/csv")
def export_csv(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    require_admin(user);s=StringIO();w=csv.writer(s);w.writerow(["Reference","Title","Status","Lifecycle","Department"])
    for p in db["projects"].find():w.writerow([p.get("reference_id",""),p.get("title",""),p.get("status",""),p.get("lifecycle_stage",""),p.get("department_id","")])
    return StreamingResponse(iter([s.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=seeds_projects.csv"})

@router.get("/export/pdf")
def export_pdf(db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    require_admin(user);b=BytesIO();p=canvas.Canvas(b,pagesize=A4);p.setFont("Helvetica-Bold",16);p.drawString(40,800,"SEEDS Campus Innovation Summary");p.setFont("Helvetica",10)
    y=760
    for project in db["projects"].find().limit(40):p.drawString(40,y,f"{project.get('reference_id','')} - {project.get('title','')} [{project.get('status','')}]" );y-=18
    p.save();b.seek(0);return StreamingResponse(b,media_type="application/pdf",headers={"Content-Disposition":"attachment; filename=seeds_report.pdf"})
