from dotenv import load_dotenv
load_dotenv()  # Load .env file FIRST

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pymongo import MongoClient
from bson import ObjectId
import gridfs
import os

app = FastAPI()

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection with debugging
MONGO_URL = os.getenv("MONGO_URL")

print("=" * 60)
print(f"MONGO_URL: {MONGO_URL}")
print("=" * 60)

if not MONGO_URL:
    raise Exception("MONGO_URL environment variable not set!")

client = MongoClient(MONGO_URL)
db = client["pdf_db"]
fs = gridfs.GridFS(db)

# Test connection
try:
    client.server_info()
    print("✅ Connected to Railway MongoDB successfully!")
except Exception as e:
    print(f"❌ Connection failed: {e}")
    raise

@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    # Validate PDF
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files allowed")
    
    # Read file bytes
    contents = await file.read()
    
    # Store in MongoDB GridFS
    file_id = fs.put(
        contents,
        filename=file.filename,
        content_type=file.content_type or "application/pdf",
    )
    
    return JSONResponse({
        "message": "PDF uploaded successfully",
        "file_id": str(file_id),
        "filename": file.filename,
    })


@app.get("/files")
def list_files():
    """List all uploaded PDFs"""
    files = []
    for doc in db.fs.files.find({}):
        files.append({
            "id": str(doc["_id"]),
            "filename": doc.get("filename"),
            "uploadDate": str(doc.get("uploadDate")),
            "size": doc.get("length"),
        })
    return {"files": files}


@app.get("/pdf/{file_id}")
def get_pdf(file_id: str):
    """Retrieve a PDF by ID"""
    try:
        grid_out = fs.get(ObjectId(file_id))
    except Exception:
        raise HTTPException(status_code=404, detail="File not found")
    
    return Response(
        content=grid_out.read(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"inline; filename={grid_out.filename}"
        }
    )
