"""MongoDB-native laboratory inventory and allocation routes."""

from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.core.database import get_db
from app.core.deps import LAB_APPROVAL_ROLES, get_current_user
from app.schemas.schemas import EquipmentCreateRequest, EquipmentUpdateRequest, LabRequestCreate, LabRequestDecision

router=APIRouter(prefix="/labs",tags=["Laboratories"])

def next_id(db,name): r=db["counters"].find_one_and_update({"_id":name},{"$inc":{"seq":1}},upsert=True,return_document=True); return r["seq"]
def obj_or_int(db,collection,value):
    try:
        oid=ObjectId(value); return db[collection].find_one({"$or":[{"_id":oid},{"id":int(value)}]})
    except Exception:
        try:return db[collection].find_one({"id":int(value)})
        except Exception:return db[collection].find_one({"id":value})

def lab_json(db,l):
    dept=db["departments"].find_one({"id":l.get("department_id")}) or {}
    return {"id":l.get("id"),"code":l.get("code",""),"name":l.get("name",""),"department_id":l.get("department_id"),"department_code":dept.get("code",""),"department_name":dept.get("name",""),"location":l.get("location",""),"capacity":l.get("capacity",0),"description":l.get("description","")}

def eq_json(db,e):
    lab=db["laboratories"].find_one({"_id":e["laboratory_id"]}) or db["laboratories"].find_one({"id":e.get("laboratory_id")}) or {}
    return {"id":e.get("id"),"laboratory_id":lab.get("id"),"laboratory_name":lab.get("name",""),"laboratory_code":lab.get("code",""),"name":e["name"],"sku":e["sku"],"category":e.get("category",""),"specifications":e.get("specifications",""),"total_quantity":e.get("total_quantity",0),"available_stock":e.get("available_stock",0),"reserved_stock":e.get("reserved_stock",0),"maintenance_status":e.get("maintenance_status","OPERATIONAL"),"updated_at":e.get("updated_at")}

@router.get("")
def list_laboratories(db:Database=Depends(get_db)): return [lab_json(db,l) for l in db["laboratories"].find().sort("code",1)]

@router.get("/equipment")
def list_equipment(laboratory_id:int|None=None,category:str|None=None,db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    q={}
    if laboratory_id:
        lab=obj_or_int(db,"laboratories",laboratory_id)
        if lab:q["laboratory_id"]={"$in":[lab["_id"],lab_id:=lab.get("id")]}
    if category:q["category"]={"$regex":category,"$options":"i"}
    return [eq_json(db,e) for e in db["equipment"].find(q).sort("name",1)]

@router.post("/equipment",status_code=201)
def create_equipment(payload:EquipmentCreateRequest,db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    if current_user["role_name"] not in {"LAB_ADMIN","INCUBATION_ADMIN","SUPER_ADMIN"}: raise HTTPException(403,"Administrator role required")
    lab=obj_or_int(db,"laboratories",payload.laboratory_id)
    if not lab: raise HTTPException(404,"Laboratory not found")
    if db["equipment"].find_one({"sku":payload.sku}): raise HTTPException(400,"Equipment SKU already exists")
    now=datetime.now(timezone.utc); available=payload.available_stock if payload.available_stock is not None else payload.total_quantity
    if available>payload.total_quantity: raise HTTPException(400,"Available stock cannot exceed total quantity")
    eid=next_id(db,"equipment")
    doc={"_id":ObjectId(),"id":eid,"laboratory_id":lab["_id"],"name":payload.name,"sku":payload.sku,"category":payload.category,"specifications":payload.specifications,"total_quantity":payload.total_quantity,"available_stock":available,"reserved_stock":payload.total_quantity-available,"maintenance_status":payload.maintenance_status,"created_at":now,"updated_at":now}
    db["equipment"].insert_one(doc); return eq_json(db,doc)

@router.put("/equipment/{equipment_id}")
def update_equipment(equipment_id:str,payload:EquipmentUpdateRequest,db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    if current_user["role_name"] not in {"LAB_ADMIN","INCUBATION_ADMIN","SUPER_ADMIN"}: raise HTTPException(403,"Administrator role required")
    e=obj_or_int(db,"equipment",equipment_id)
    if not e:raise HTTPException(404,"Equipment not found")
    changes={k:v for k,v in payload.model_dump(exclude_none=True).items()}
    total=changes.get("total_quantity",e["total_quantity"]); available=changes.get("available_stock",e["available_stock"])
    if available<0 or available>total:raise HTTPException(400,"Available stock must be between zero and total quantity")
    changes.update({"reserved_stock":total-available,"updated_at":datetime.now(timezone.utc)})
    db["equipment"].update_one({"_id":e["_id"]},{"$set":changes});e.update(changes);return eq_json(db,e)

@router.get("/requests")
def list_lab_requests(db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    q={}
    if current_user["role_name"]=="STUDENT":q={"requested_by":current_user["_id"]}
    out=[]
    for r in db["lab_requests"].find(q).sort("created_at",-1):
        project=db["projects"].find_one({"_id":r["project_id"]}) or {};lab=db["laboratories"].find_one({"_id":r["laboratory_id"]}) or {};user=db["users"].find_one({"_id":r["requested_by"]}) or {}
        allocations=[]
        for a in db["equipment_allocations"].find({"lab_request_id":r["_id"]}):
            eq=db["equipment"].find_one({"_id":a["equipment_id"]}) or {}
            allocations.append({"id":a.get("id"),"equipment_id":eq.get("id"),"equipment_name":eq.get("name",""),"sku":eq.get("sku",""),"quantity":a["quantity"],"status":a["status"],"permission_code":a.get("permission_code",""),"allocated_at":a.get("allocated_at"),"returned_at":a.get("returned_at")})
        out.append({"id":r.get("id"),"permission_id":r.get("permission_id",""),"project_id":project.get("id"),"project_title":project.get("title",""),"project_reference_id":project.get("reference_id",""),"requested_by":r["requested_by"],"requester_name":user.get("full_name",""),"laboratory_id":lab.get("id"),"laboratory_name":lab.get("name",""),"laboratory_location":lab.get("location",""),"status":r["status"],"usage_duration":r.get("usage_duration",""),"preferred_dates":r.get("preferred_dates",""),"scheduled_slot":r.get("scheduled_slot",""),"purpose":r.get("purpose",""),"remarks":r.get("remarks",""),"created_at":r.get("created_at"),"allocations":allocations})
    return out

@router.post("/requests",status_code=201)
def create_lab_request(payload:LabRequestCreate,db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    project=obj_or_int(db,"projects",payload.project_id)
    lab=obj_or_int(db,"laboratories",payload.laboratory_id)
    if not project or not lab:raise HTTPException(404,"Project or laboratory not found")
    now=datetime.now(timezone.utc);rid=next_id(db,"lab_requests")
    doc={"_id":ObjectId(),"id":rid,"permission_id":f"LAB-{datetime.now().year}-{rid:04d}","project_id":project["_id"],"laboratory_id":lab["_id"],"requested_by":current_user["_id"],"status":"PENDING","usage_duration":payload.usage_duration,"preferred_dates":payload.preferred_dates,"purpose":"","remarks":"","items":[i.model_dump() for i in payload.items],"created_at":now,"updated_at":now}
    db["lab_requests"].insert_one(doc)
    db["notifications"].insert_one({"recipient_id":lab.get("lab_admin_id") or current_user["_id"],"title":"New laboratory request","message":project.get("title","Project") + " requested laboratory access","notification_type":"LAB","is_read":False,"created_at":now})
    return {"id":rid,"permission_id":doc["permission_id"],"status":"PENDING"}

@router.post("/requests/{request_id}/decision")
def decide_lab_request(request_id:str,payload:LabRequestDecision,db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    if current_user["role_name"] not in LAB_APPROVAL_ROLES:raise HTTPException(403,"Lab approval role required")
    r=obj_or_int(db,"lab_requests",request_id)
    if not r:raise HTTPException(404,"Lab request not found")
    now=datetime.now(timezone.utc)
    if payload.action.upper()=="REJECT":
        db["lab_requests"].update_one({"_id":r["_id"]},{"$set":{"status":"REJECTED","remarks":payload.remarks,"updated_at":now}});return {"message":"Lab request rejected"}

    allocations=[]
    for item in r.get("items",[]):
        eq=obj_or_int(db,"equipment",item["equipment_id"])
        if not eq:raise HTTPException(404,"Equipment not found")
        qty=item["quantity"]
        result=db["equipment"].find_one_and_update({"_id":eq["_id"],"available_stock":{"$gte":qty}},{"$inc":{"available_stock":-qty,"reserved_stock":qty},"$set":{"updated_at":now}},return_document=True)
        if not result:raise HTTPException(409,"Insufficient available equipment stock")
        aid=next_id(db,"equipment_allocations")
        allocation={"_id":ObjectId(),"id":aid,"lab_request_id":r["_id"],"equipment_id":eq["_id"],"quantity":qty,"status":"ALLOCATED","permission_code":r["permission_id"],"allocated_at":now,"returned_at":None}
        db["equipment_allocations"].insert_one(allocation);allocations.append(allocation)
    db["lab_requests"].update_one({"_id":r["_id"]},{"$set":{"status":"APPROVED","scheduled_slot":payload.scheduled_slot,"remarks":payload.remarks,"updated_at":now}})
    db["notifications"].insert_one({"recipient_id":r["requested_by"],"title":"Laboratory request approved","message":r["permission_id"],"notification_type":"LAB","is_read":False,"created_at":now})
    return {"message":"Lab request approved","allocations":allocations}

@router.post("/allocations/{allocation_id}/return")
def return_equipment(allocation_id:str,db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    a=obj_or_int(db,"equipment_allocations",allocation_id)
    if not a:raise HTTPException(404,"Allocation not found")
    if a["status"]=="RETURNED":return {"message":"Allocation already returned"}
    now=datetime.now(timezone.utc)
    db["equipment"].update_one({"_id":a["equipment_id"]},{"$inc":{"available_stock":a["quantity"],"reserved_stock":-a["quantity"]},"$set":{"updated_at":now}})
    db["equipment_allocations"].update_one({"_id":a["_id"]},{"$set":{"status":"RETURNED","returned_at":now}})
    return {"message":"Equipment returned successfully"}

@router.get("/allocations")
def list_allocations(db:Database=Depends(get_db),current_user:dict=Depends(get_current_user)):
    out=[]
    for a in db["equipment_allocations"].find().sort("allocated_at",-1):
        eq=db["equipment"].find_one({"_id":a["equipment_id"]}) or {}
        out.append({"id":a.get("id"),"equipment_id":eq.get("id"),"equipment_name":eq.get("name",""),"sku":eq.get("sku",""),"quantity":a["quantity"],"status":a["status"],"permission_code":a.get("permission_code",""),"allocated_at":a.get("allocated_at"),"returned_at":a.get("returned_at")})
    return out
