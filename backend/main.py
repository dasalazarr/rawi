from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from typing import Optional
import os
import redis

from agent.graph import agent_app
from oratorium_analysis import analyze_speech, format_speech_report
from transcription import save_upload_file, transcribe_audio_file

app = FastAPI(
    title="Oratorium API",
    description="Backend API for Oratorium — Voice-to-Prompt Architect",
    version="0.1.0"
)

# Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://oratorium:password@postgres:5432/oratorium")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database Setup
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Redis Setup
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def read_root():
    return {"message": "Welcome to Oratorium API", "status": "running"}

@app.get("/health")
def health_check(db = Depends(get_db)):
    health_status = {
        "api": "healthy",
        "database": "unknown",
        "redis": "unknown"
    }
    
    # Check Database
    try:
        db.execute(text("SELECT 1"))
        health_status["database"] = "connected"
    except Exception as e:
        health_status["database"] = f"error: {str(e)}"
        
    # Check Redis
    try:
        redis_client.ping()
        health_status["redis"] = "connected"
    except Exception as e:
        health_status["redis"] = f"error: {str(e)}"
        
    return health_status

class PromptRequest(BaseModel):
    transcript: str
    context: Optional[str] = None

@app.post("/improve-prompt")
async def improve_prompt(request: PromptRequest):
    """
    Takes a raw transcript and returns a structured, high-quality prompt using the Meta-Prompting Agent.
    """
    try:
        print(f"DEBUG: Processing improve-prompt request. Transcript length: {len(request.transcript)}")
        print(f"DEBUG: Transcript sample: {request.transcript[:100]}...")
        
        # Invoke the LangGraph agent
        print("DEBUG: Invoking agent_app...")
        result = agent_app.invoke({"transcript": request.transcript})
        print(f"DEBUG: Agent result keys: {result.keys()}")
        
        if result.get("error"):
            print(f"ERROR: Agent returned error: {result['error']}")
            raise HTTPException(status_code=500, detail=result["error"])
            
        return {
            "original_transcript": request.transcript,
            "improved_prompt": result.get("improved_prompt")
        }
    except Exception as e:
        print(f"CRITICAL ERROR in improve-prompt: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/process-audio")
async def process_audio(file: UploadFile = File(...)):
    try:
        file_location = await save_upload_file(file)
        file_size = os.path.getsize(file_location)
        print(f"DEBUG: Received file size: {file_size} bytes")

        try:
            transcription_result = await transcribe_audio_file(file_location)
            return {
                "message": "Success", 
                "filename": file.filename, 
                "transcription": transcription_result["transcription"]
            }
        except Exception as dg_error:
            print(f"Deepgram error: {dg_error}")
            raise HTTPException(status_code=502, detail=f"Transcription failed: {str(dg_error)}")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze-speech")
async def analyze_uploaded_speech(file: UploadFile = File(...)):
    try:
        file_location = await save_upload_file(file)
        transcription_result = await transcribe_audio_file(file_location)
        analysis = analyze_speech(
            transcription_result["transcription"],
            transcription_result["words"],
        )
        report = format_speech_report(transcription_result["transcription"], analysis)

        return {
            "message": "Success",
            "filename": file.filename,
            "transcription": transcription_result["transcription"],
            "speech_analysis": analysis,
            "coaching_report": report,
        }
    except ValueError as missing_key_error:
        raise HTTPException(status_code=500, detail=str(missing_key_error))
    except Exception as analysis_error:
        print(f"Oratorium analysis error: {analysis_error}")
        raise HTTPException(status_code=502, detail=f"Speech analysis failed: {str(analysis_error)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
