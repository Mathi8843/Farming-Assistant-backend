from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI(
    title="Agricultural AI Assistant API",
    description="Backend API for AI-powered agricultural decision support system",
    version="1.0.0"
)

# CORS middleware to allow requests from React Native app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "message": "Agricultural AI Assistant API",
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

# Import and include routes
from routes import auth, profile
from routes import crop, weather, market, nlp, disease, voice, activity

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(crop.router)
app.include_router(weather.router)
app.include_router(market.router)
app.include_router(nlp.router)
app.include_router(disease.router)
app.include_router(voice.router)
app.include_router(activity.router)

# Initialize database on startup
from database import init_db

@app.on_event("startup")
async def startup_event():
    init_db()
    print("Database initialized successfully")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
