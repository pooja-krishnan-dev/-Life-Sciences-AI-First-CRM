import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextlib import asynccontextmanager
from typing import List, Optional
from datetime import datetime

import uvicorn
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from backend.database import engine, Base, get_db
from backend.models import HCP, Product, Interaction, FollowUp
from backend.schemas import (
    HCPOut, HCPCreate,
    ProductOut,
    InteractionOut, InteractionCreate,
    FollowUpOut,
    ChatRequest, ChatResponse,
)
from backend.agent import process_agent_chat


# ─── Lifespan (replaces deprecated on_event) ──────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables, seed if empty
    Base.metadata.create_all(bind=engine)
    db = Session(bind=engine)
    try:
        if db.query(HCP).count() == 0:
            print("[startup] Empty database – seeding...")
            from backend.seed import seed_db
            seed_db()
    except Exception as exc:
        print(f"[startup] Seed error: {exc}")
    finally:
        db.close()
    yield
    # Shutdown: nothing to clean up for SQLite


# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="AI-First CRM HCP Module API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Health ───────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


# ─── HCPs ─────────────────────────────────────────────────────────────────────

@app.get("/api/hcps", response_model=List[HCPOut])
def get_hcps(db: Session = Depends(get_db)):
    return db.query(HCP).all()

@app.get("/api/hcps/{hcp_id}", response_model=HCPOut)
def get_hcp(hcp_id: int, db: Session = Depends(get_db)):
    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")
    return hcp

@app.post("/api/hcps", response_model=HCPOut, status_code=201)
def create_hcp(hcp: HCPCreate, db: Session = Depends(get_db)):
    db_hcp = HCP(**hcp.model_dump())
    db.add(db_hcp)
    try:
        db.commit()
        db.refresh(db_hcp)
        return db_hcp
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))


# ─── Products ─────────────────────────────────────────────────────────────────

@app.get("/api/products", response_model=List[ProductOut])
def get_products(db: Session = Depends(get_db)):
    return db.query(Product).all()


# ─── Interactions ─────────────────────────────────────────────────────────────

@app.get("/api/interactions", response_model=List[InteractionOut])
def get_interactions(hcp_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(Interaction)
    if hcp_id:
        q = q.filter(Interaction.hcp_id == hcp_id)
    return q.order_by(Interaction.interaction_date.desc()).all()

@app.post("/api/interactions", response_model=InteractionOut, status_code=201)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    hcp = db.query(HCP).filter(HCP.id == payload.hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")

    db_obj = Interaction(**payload.model_dump())
    db.add(db_obj)
    try:
        db.commit()
        db.refresh(db_obj)
        _sync_followup(db, db_obj)
        return db_obj
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))

@app.put("/api/interactions/{interaction_id}", response_model=InteractionOut)
def update_interaction(interaction_id: int, payload: InteractionCreate, db: Session = Depends(get_db)):
    db_obj = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not db_obj:
        raise HTTPException(status_code=404, detail="Interaction not found")

    for k, v in payload.model_dump().items():
        setattr(db_obj, k, v)
    try:
        db.commit()
        db.refresh(db_obj)
        _sync_followup(db, db_obj)
        return db_obj
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))


def _sync_followup(db: Session, interaction: Interaction) -> None:
    """Keep the follow_ups table in sync with the interaction record."""
    if interaction.follow_up_required and interaction.follow_up_date and interaction.follow_up_notes:
        fu = db.query(FollowUp).filter(FollowUp.interaction_id == interaction.id).first()
        if fu:
            fu.due_date = interaction.follow_up_date
            fu.task_description = interaction.follow_up_notes
        else:
            fu = FollowUp(
                interaction_id=interaction.id,
                hcp_id=interaction.hcp_id,
                task_description=interaction.follow_up_notes,
                due_date=interaction.follow_up_date,
                status="pending",
            )
            db.add(fu)
        db.commit()
    else:
        db.query(FollowUp).filter(FollowUp.interaction_id == interaction.id).delete()
        db.commit()


# ─── Follow-ups ───────────────────────────────────────────────────────────────

@app.get("/api/followups", response_model=List[FollowUpOut])
def get_followups(
    hcp_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(FollowUp)
    if hcp_id:
        q = q.filter(FollowUp.hcp_id == hcp_id)
    if status:
        q = q.filter(FollowUp.status == status)
    return q.order_by(FollowUp.due_date.asc()).all()

@app.put("/api/followups/{followup_id}", response_model=FollowUpOut)
def update_followup_status(followup_id: int, status_update: str, db: Session = Depends(get_db)):
    fu = db.query(FollowUp).filter(FollowUp.id == followup_id).first()
    if not fu:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    if status_update not in ("pending", "completed"):
        raise HTTPException(status_code=400, detail="status must be 'pending' or 'completed'")

    fu.status = status_update
    try:
        db.commit()
        db.refresh(fu)
        return fu
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))


# ─── Chat / Agent ─────────────────────────────────────────────────────────────

@app.post("/api/chat", response_model=ChatResponse)
def chat_agent(payload: ChatRequest):
    try:
        history = [{"sender": m.sender, "text": m.text} for m in payload.history]
        result = process_agent_chat(
            user_message=payload.message,
            hcp_id=payload.hcp_id,
            history=history,
        )
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent error: {exc}")


# ─── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from backend.config import HOST, PORT
    uvicorn.run("backend.main:app", host=HOST, port=PORT, reload=True)
