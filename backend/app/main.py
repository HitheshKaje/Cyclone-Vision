import os
import sys
import time
import json
from datetime import datetime

# Ensure immediate console output flushing
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(line_buffering=True)
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(line_buffering=True)

from contextlib import asynccontextmanager
from fastapi import FastAPI, File, UploadFile, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

# Ensure app directory is on path
APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from services.ml_service import ml_service
from services.cloud_vision_service import cloud_vision_service
from services.db import init_db, get_db
from services.lighthouse_service import lighthouse_manager
from routes import detection, intensity, classification, live_map, citizen, track, auth, analysis, fisherman, settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan handler:
    Initializes MongoDB connection and seeds admin user.
    Note: EfficientNetB0 local models are retained on disk but not loaded into memory
    per user configuration to use Google Gemini Vision API exclusively.
    """
    init_db()
    yield
    # Cleanup logic if needed at shutdown


app = FastAPI(
    title="CycloneVision API",
    description="AI-Driven Tropical Cyclone Detection and Monitoring API",
    lifespan=lifespan
)

# Setup CORS to allow React frontend across localhost and 127.0.0.1
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8001",
        "http://127.0.0.1:8001",
    ],
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include existing routes
app.include_router(auth.router, prefix="/api")
app.include_router(detection.router, prefix="/api")
app.include_router(intensity.router, prefix="/api")
app.include_router(classification.router, prefix="/api")
app.include_router(live_map.router, prefix="/api")
app.include_router(citizen.router, prefix="/api")
app.include_router(track.router, prefix="/api")
app.include_router(analysis.router, prefix="/api")
app.include_router(fisherman.router, prefix="/api")
app.include_router(settings.router, prefix="/api")


@app.websocket("/ws/lighthouse")
@app.websocket("/api/ws/lighthouse")
async def websocket_lighthouse_endpoint(websocket: WebSocket, device_id: str = "LIGHTHOUSE_001"):
    """
    WebSocket channel for the Digital Lighthouse mobile application.
    Enables instant bi-directional command delivery and acknowledgement tracking.
    """
    await lighthouse_manager.connect(websocket, device_id)
    try:
        # Send initial registration acknowledgement to the mobile unit
        await websocket.send_text(json.dumps({
            "action": "REGISTERED",
            "device_id": device_id,
            "status": "NORMAL",
            "message": "Connected to CycloSafe Command Center."
        }))

        while True:
            data_text = await websocket.receive_text()
            try:
                msg = json.loads(data_text)
                msg_type = msg.get("type") or msg.get("action")
                if msg_type == "REGISTER":
                    dev_id = msg.get("device_id", device_id)
                    await websocket.send_text(json.dumps({
                        "action": "REGISTERED",
                        "device_id": dev_id,
                        "status": "NORMAL",
                        "timestamp": datetime.utcnow().isoformat()
                    }))
                elif msg_type == "ACK":
                    lighthouse_manager.record_ack(device_id, msg)
                elif msg_type in ("PING", "HEARTBEAT"):
                    lighthouse_manager.update_heartbeat(device_id)
                    await websocket.send_text(json.dumps({
                        "type": "PONG",
                        "device_id": device_id,
                        "timestamp": datetime.utcnow().isoformat()
                    }))
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        lighthouse_manager.disconnect(websocket)
    except Exception as e:
        print(f"[Lighthouse WS] Connection exception: {e}")
        lighthouse_manager.disconnect(websocket)


@app.post("/api/analyze")
async def analyze_cyclone_image(image: UploadFile = File(...)):
    """
    Unified Single-Request Pipeline powered by Google Gemini 2.5 Flash Vision AI:
      Upload Image
      -> Gemini Multimodal Vision Inference
      -> Objective 1 Cyclone Detection
      -> Objective 2 Intensity Estimation
      -> Objective 3 WMO Classification & Dvorak T-number
    """
    if not image.filename.lower().endswith(('.png', '.jpg', '.jpeg', '.tiff', '.tif')):
        raise HTTPException(status_code=400, detail="Unsupported file format. Please upload an image.")

    try:
        image_bytes = await image.read()
        mime_type = image.content_type or ("image/png" if image.filename.lower().endswith(".png") else "image/jpeg")

        # 0. Domain Ingestion Gate: Reject non-satellite images (human, chart, coffee, lake, random)
        img_bgr = ml_service.decode_image_bytes(image_bytes)
        is_valid_domain, domain_reason = ml_service.validate_satellite_domain(img_bgr)
        if not is_valid_domain:
            return {
                "detection": {
                    "success": True,
                    "prediction": "Invalid Satellite Image",
                    "status": "INVALID IMAGE (NOT A SATELLITE IMAGE)",
                    "status_label": "Invalid Satellite Image",
                    "is_cyclone": False,
                    "is_valid_satellite": False,
                    "confidence": 0.0,
                    "confidence_percent": 0.0,
                    "validation_message": domain_reason,
                    "description": domain_reason,
                    "source": "Satellite Domain Ingestion Gate"
                },
                "intensity": None,
                "classification": None,
                "total_time_ms": 0.0,
                "source": "Satellite Domain Ingestion Gate"
            }

        try:
            return cloud_vision_service.full_pipeline_with_gemini(image_bytes, mime_type=mime_type)
        except Exception as g_err:
            raise HTTPException(
                status_code=502,
                detail=f"Google Gemini Vision API analysis error: {str(g_err)}. Please add fresh API keys."
            )

    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
def read_root():
    return {
        "message": "Welcome to CycloneVision API",
        "engine": "Google Gemini Vision Cloud AI (API Only)",
        "status": "Online"
    }

@app.get("/api/system/status")
def get_system_status():
    import json
    
    # Try to load real metrics from disk
    dataset_name = "NASA GIBS / TCIR / Google Gemini Vision"
    images_count = "Not available"
    version = "v2.0-API"
    last_updated = "Not available"
    
    metrics_path = os.path.join(APP_DIR, "..", "outputs", "metrics", "results.json")
    if os.path.exists(metrics_path):
        try:
            with open(metrics_path, "r") as f:
                data = json.load(f)
                images_count = data.get("total_test_images", "Not available")
                version = "v1.0"
                last_updated = time.ctime(os.path.getmtime(metrics_path))
        except:
            pass

    return {
        "status": {
            "api": "Online",
            "database": "Online (MongoDB: cyclosafe)" if get_db() is not None else "Offline (MongoDB unavailable)",
            "model": "Online (Google Gemini Vision API)"
        },
        "model_version": "Google Gemini Vision Cloud API (Active)",
        "dataset": {
            "name": dataset_name,
            "images": images_count,
            "classes": ["No_Cyclone", "Cyclone"],
            "version": version,
            "last_updated": last_updated
        }
    }


if __name__ == "__main__":
    import uvicorn
    os.chdir(APP_DIR)
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
