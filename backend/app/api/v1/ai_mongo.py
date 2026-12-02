"""MongoDB-native AI status and proposal analysis routes with deterministic fallback."""

from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.schemas.schemas import AIAnalyzePayload

router=APIRouter(prefix="/ai",tags=["AI Assistant"])
settings=get_settings()

@router.get("/status")
def ai_status():return {"provider":"Google Gemini" if settings.GEMINI_API_KEY else "Local deterministic fallback","configured":bool(settings.GEMINI_API_KEY),"gemini_configured":bool(settings.GEMINI_API_KEY)}

@router.post("/categorize")
def categorize(payload:AIAnalyzePayload,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    text=f"{payload.title} {payload.description} {payload.problem_statement}".lower();categories=[("Internet of Things","iot sensor smart embedded"),("Artificial Intelligence","ai machine learning data"),("Healthcare","health medical patient"),("Renewable Energy","solar energy power"),("Agriculture","agriculture crop soil farm")]
    category=next((name for name,words in categories if any(w in text for w in words.split())),"Other");return {"category":category,"confidence":0.8,"is_fallback":not bool(settings.GEMINI_API_KEY)}

@router.post("/similar")
def similar(payload:AIAnalyzePayload,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    tokens=set(payload.title.lower().split())-{"the","and","for"};results=[]
    for p in db["projects"].find():
        pt=set(p.get("title","").lower().split());overlap=len(tokens&pt)
        if overlap:results.append({"id":p["id"],"title":p["title"],"reference_id":p.get("reference_id",""),"similarity":round(overlap/max(1,len(tokens)),2)})
    return {"results":sorted(results,key=lambda r:r["similarity"],reverse=True)[:10],"is_fallback":not bool(settings.GEMINI_API_KEY)}

@router.post("/recommend-equipment")
def recommend(payload:dict,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    text=str(payload).lower();q={"maintenance_status":"OPERATIONAL","available_stock":{"$gt":0}}
    if "sensor" in text:q["category"]={"$regex":"sensor|microcontroller","$options":"i"}
    return {"recommendations":[{"equipment_id":e["id"],"name":e["name"],"available_stock":e["available_stock"]} for e in db["equipment"].find(q).limit(10)],"is_fallback":True}

@router.post("/improve")
def improve(payload:AIAnalyzePayload,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    suggestions=[]
    if len(payload.description)<40:suggestions.append("Expand the description with measurable impact.")
    if len(payload.problem_statement)<20:suggestions.append("Define the target users and root problem clearly.")
    if len(payload.proposed_solution)<20:suggestions.append("Describe the architecture and validation plan.")
    return {"suggestions":suggestions or ["Add an implementation timeline and success metrics."],"is_fallback":True}

@router.post("/projects/{project_id}/summarize")
def summarize(project_id:str,db:Database=Depends(get_db),user:dict=Depends(get_current_user)):
    try:q={"$or":[{"id":int(project_id)},{"_id":ObjectId(project_id)}]}
    except Exception:q={"id":project_id}
    p=db["projects"].find_one(q)
    if not p:raise HTTPException(404,"Project not found")
    summary={"summary":p.get("description",""),"problem":p.get("problem_statement",""),"solution":p.get("proposed_solution",""),"status":p.get("status","")}
    db["ai_analysis"].insert_one({"_id":ObjectId(),"project_id":p["_id"],"analysis_type":"PROJECT_SUMMARY","content":summary,"is_fallback":not bool(settings.GEMINI_API_KEY),"created_at":datetime.now(timezone.utc)})
    db["projects"].update_one({"_id":p["_id"]},{"$set":{"ai_summary":summary}})
    return summary
