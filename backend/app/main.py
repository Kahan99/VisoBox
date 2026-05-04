from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="VisoBox Face Detection API")

# CORS (Cross-Origin Resource Sharing)
# This allows our React frontend (running on port 3000) 
# to talk to our FastAPI backend (running on port 8000).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In a real app, you would limit this to your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Welcome to the Face Detection API! The backend is running."}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
