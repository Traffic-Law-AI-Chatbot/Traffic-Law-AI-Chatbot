"""
Sri Lanka Traffic Law AI Chatbot - FastAPI Backend Application
Handles WhatsApp Cloud API Webhooks, Direct Chat API, and Knowledge Base Admin.
"""

import os
import sys
import logging
from typing import Dict, Any, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response, BackgroundTasks, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Ensure project root and subdirectories are on sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
for p in [PROJECT_ROOT, os.path.join(PROJECT_ROOT, "ai-rag"), os.path.join(PROJECT_ROOT, "whatsapp-integration")]:
    if p not in sys.path:
        sys.path.insert(0, p)

from backend.config import settings
from rag_engine import TrafficLawRAGEngine
from client import WhatsAppClient
from parser import parse_whatsapp_webhook
from simulator import create_simulated_webhook_payload

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("traffic_law_backend")

# Global Services
rag_engine: Optional[TrafficLawRAGEngine] = None
whatsapp_client: Optional[WhatsAppClient] = None


def get_rag_engine() -> TrafficLawRAGEngine:
    """Lazy initialize RAG engine if not initialized."""
    global rag_engine
    if rag_engine is None:
        rag_engine = TrafficLawRAGEngine(chroma_dir=settings.CHROMA_DB_DIR)
    return rag_engine


def get_whatsapp_client() -> WhatsAppClient:
    """Lazy initialize WhatsApp client if not initialized."""
    global whatsapp_client
    if whatsapp_client is None:
        whatsapp_client = WhatsAppClient(
            phone_number_id=settings.WHATSAPP_PHONE_NUMBER_ID,
            access_token=settings.WHATSAPP_TOKEN
        )
    return whatsapp_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: initialize RAG engine and WhatsApp client on startup."""
    logger.info("Initializing Sri Lanka Traffic Law AI Chatbot services...")
    get_rag_engine()
    get_whatsapp_client()
    logger.info("Services successfully initialized.")
    yield
    logger.info("Shutting down backend services.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="WhatsApp-Based AI Chatbot for Sri Lankan Traffic Law and Violation Assistance",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Static Files
STATIC_DIR = os.path.join(BASE_DIR, "static")
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# Pydantic Schemas
class ChatRequest(BaseModel):
    message: str = Field(..., description="User traffic law question in English, Sinhala, or Singlish")
    session_id: Optional[str] = Field(None, description="Optional conversation session ID")


class ChatResponse(BaseModel):
    answer: str
    status: str
    verified: bool
    sources: list


class SimWhatsAppRequest(BaseModel):
    message: str
    sender: str = "94771234567"


# Background Task for WhatsApp message delivery
def process_and_send_whatsapp_message(sender_phone: str, message_text: str, message_id: str):
    """Background worker to query RAG engine and deliver response via WhatsApp Cloud API."""
    try:
        engine = get_rag_engine()
        client = get_whatsapp_client()
        logger.info(f"Processing WhatsApp message from {sender_phone}: {message_text}")
        result = engine.process_query(message_text, session_id=sender_phone)
        answer_text = result["answer"]

        # Send back to WhatsApp
        client.send_text_message(recipient_phone=sender_phone, message_text=answer_text)
        logger.info(f"WhatsApp response successfully dispatched to {sender_phone}")
    except Exception as e:
        logger.error(f"Error processing WhatsApp message for {sender_phone}: {e}")


# ==========================================
# ROUTES
# ==========================================

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve Web Chat & WhatsApp Simulator UI."""
    index_file = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return HTMLResponse("<h2>Sri Lanka Traffic Law AI Chatbot Backend is Running.</h2>")


@app.get("/health")
async def health_check():
    """Health check endpoint for system monitoring and validation."""
    engine = get_rag_engine()
    client = get_whatsapp_client()
    chroma_ok = engine is not None and engine.collection is not None
    catalog_count = len(engine.catalog) if engine else 0
    chroma_count = engine.collection.count() if chroma_ok else 0

    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.VERSION,
        "rag_engine": {
            "ready": engine is not None,
            "catalog_items": catalog_count,
            "chroma_chunks": chroma_count
        },
        "whatsapp_integration": {
            "configured": client.is_configured if client else False,
            "verify_token_set": bool(settings.WHATSAPP_VERIFY_TOKEN)
        }
    }


# FR-01 & FR-08: WhatsApp Cloud API Webhook Endpoints
@app.get("/webhook")
async def verify_whatsapp_webhook(
    hub_mode: Optional[str] = Query(None, alias="hub.mode"),
    hub_verify_token: Optional[str] = Query(None, alias="hub.verify_token"),
    hub_challenge: Optional[str] = Query(None, alias="hub.challenge"),
):
    """
    Meta WhatsApp Cloud API Webhook Verification.
    Validates hub.verify_token matches configured WHATSAPP_VERIFY_TOKEN.
    """
    logger.info(f"Received webhook verification: mode={hub_mode}, token={hub_verify_token}")
    if hub_mode == "subscribe" and hub_verify_token == settings.WHATSAPP_VERIFY_TOKEN:
        logger.info("Webhook verification challenge successful!")
        return Response(content=hub_challenge, media_type="text/plain")
    logger.warning("Webhook verification challenge failed: Token mismatch.")
    raise HTTPException(status_code=403, detail="Verification token mismatch")


@app.post("/webhook")
async def receive_whatsapp_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    FR-01: Receive User Questions through WhatsApp.
    FR-08: Process via AI/RAG and send response back through WhatsApp Cloud API.
    """
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    parsed_messages = parse_whatsapp_webhook(body)
    for msg in parsed_messages:
        # Offload RAG processing and WhatsApp delivery to background task
        background_tasks.add_task(
            process_and_send_whatsapp_message,
            sender_phone=msg["from"],
            message_text=msg["text"],
            message_id=msg["message_id"]
        )

    # Meta requires immediate 200 OK
    return {"status": "received", "count": len(parsed_messages)}


# Direct Chat API for Web UI & Programmatic Access
@app.post("/api/chat", response_model=ChatResponse)
async def api_chat(req: ChatRequest):
    """
    Direct Chat API endpoint.
    Processes user query and returns structured answer with verified sources.
    """
    engine = get_rag_engine()
    result = engine.process_query(req.message, session_id=req.session_id)
    return ChatResponse(
        answer=result["answer"],
        status=result["status"],
        verified=result["verified"],
        sources=result["sources"]
    )


# WhatsApp Webhook Simulator API for Local Testing
@app.post("/api/whatsapp/simulate")
async def api_whatsapp_simulate(req: SimWhatsAppRequest):
    """Simulates an incoming WhatsApp message from Meta Cloud API."""
    engine = get_rag_engine()
    result = engine.process_query(req.message, session_id=req.sender)
    return {
        "status": "success",
        "recipient": req.sender,
        "answer": result["answer"],
        "sources": result["sources"]
    }


# Knowledge Base Categories & Stats
@app.get("/api/categories")
async def get_categories():
    """Return the official 6 knowledge base categories and sample questions."""
    return {
        "categories": [
            {"id": 1, "name": "Traffic Rules", "description": "Lane discipline, speed limits, right of way, roundabouts, solid lines"},
            {"id": 2, "name": "Traffic Violations", "description": "Specific offenses under Motor Traffic Act (Chapter 203) with sections"},
            {"id": 3, "name": "Fines and Penalties", "description": "Spot fines schedule (Gazette 2352/29), 14-day post office rules, minimum LKR 25,000 court offenses"},
            {"id": 4, "name": "Road Signs", "description": "Danger warning, regulatory prohibitory, mandatory signs, and zebra crossings"},
            {"id": 5, "name": "Driving Regulations", "description": "Driver license classes (A, B, C, D), learner permits, revenue license, third-party insurance"},
            {"id": 6, "name": "Frequently Asked Questions", "description": "Bilingual FAQs covering common police inspection and violation questions"}
        ]
    }


@app.get("/api/knowledge-base/stats")
async def get_knowledge_base_stats():
    """Knowledge Base statistics and source register status."""
    engine = get_rag_engine()
    chroma_count = engine.collection.count() if (engine and engine.collection) else 0
    catalog_count = len(engine.catalog) if engine else 0
    return {
        "total_catalog_laws": catalog_count,
        "total_vector_chunks": chroma_count,
        "primary_acts": ["Motor Traffic Act (Chapter 203)", "Act No. 8 of 2009"],
        "primary_gazettes": ["Gazette No. 2352/29 (2023)", "Gazette No. 1940/21 (2015)", "Gazette No. 1763/26 (2012)"],
        "collection_name": "sri_lanka_traffic_laws"
    }


# UC-07: Update Knowledge Base
@app.post("/api/knowledge-base/reindex")
async def reindex_knowledge_base():
    """Admin endpoint to reindex knowledge base documents into ChromaDB."""
    global rag_engine
    try:
        from knowledge_base.ingest import index_knowledge_base
    except ImportError:
        # Fallback path
        sys.path.insert(0, os.path.join(PROJECT_ROOT, "knowledge-base"))
        from ingest import index_knowledge_base

    total = index_knowledge_base()
    # Reconnect RAG engine
    rag_engine = TrafficLawRAGEngine(chroma_dir=settings.CHROMA_DB_DIR)
    return {"status": "success", "indexed_chunks": total}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
