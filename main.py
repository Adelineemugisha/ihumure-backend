from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers.router import router

app = FastAPI(
    title="Ihumure Support API",
    description="Decoupled Clean Architecture Engine Backend mapping to PostgreSQL.",
    version="1.0.0"
)

# --- ADD CORS MIDDLEWARE PERMISSIONS TO STOP 405 ERRORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allows your Flutter browser screen to connect safely
    allow_credentials=True,
    allow_methods=["*"], # Allows POST, GET, PUT, OPTIONS, and DELETE methods
    allow_headers=["*"],
)

# Attach the combined layered routers module seamlessly
app.include_router(router)

@app.get("/")
def read_root():
    return {"status": "online", "application": "Ihumure Core Engine Server Framework"}
