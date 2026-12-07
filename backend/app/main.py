import os
from pathlib import Path
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import engine, Base, get_db
from backend.app.models.db_models import UserProfile
from backend.app.api import inboxes, briefings, profile
from backend.app.services.scheduler_service import start_scheduler

# Create DB tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Multi-Inbox AI Executive Assistant & Opportunity Engine"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from backend.app.api import inboxes, briefings, profile, demo

# API Routers
app.include_router(inboxes.router, prefix=settings.API_V1_STR)
app.include_router(briefings.router, prefix=settings.API_V1_STR)
app.include_router(profile.router, prefix=settings.API_V1_STR)
app.include_router(demo.router, prefix=settings.API_V1_STR)

# Top-level Flutter-compatible endpoint
@app.get("/briefing/latest")
def flutter_compatible_latest_briefing(db: Session = Depends(get_db)):
    """Direct Flutter app endpoint compatible with existing briefing_screen.dart"""
    return briefings.get_mobile_compatible_briefings(db=db)

# Direct APK Download endpoint for mobile phone testing
@app.get("/download/apk")
def download_apk():
    apk_path = Path(__file__).resolve().parent.parent.parent / "InboxAI-Executive-Latest.apk"
    if apk_path.exists():
        return FileResponse(
            apk_path,
            media_type="application/vnd.android.package-archive",
            filename="InboxAI-Executive-Latest.apk"
        )
    raise HTTPException(status_code=404, detail="APK not found")

@app.get("/api/v1/network-info")
def get_network_info():
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        local_ip = "127.0.0.1"
    return {
        "local_ip": local_ip,
        "mobile_dashboard_url": f"http://{local_ip}:8000",
        "mobile_apk_url": f"http://{local_ip}:8000/download/apk"
    }

# Frontend Path
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    def serve_dashboard():
        return FileResponse(FRONTEND_DIR / "index.html")

@app.on_event("startup")
def on_startup():
    # Initialize default profile if empty
    from backend.app.core.database import SessionLocal
    db = SessionLocal()
    try:
        p = db.query(UserProfile).first()
        if not p:
            db.add(UserProfile(
                name="Arsha",
                academic_status="1st Year B.Tech CSE",
                target_interests="Scholarships (FFE, Tata Pankh, Reliance), Hackathons (SIH, Devfolio, Unstop), AI Builder Tech News (FastAPI, Groq, Voice AI)"
            ))
            db.commit()
    finally:
        db.close()

    # Start APScheduler
    start_scheduler()

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": settings.APP_NAME}
