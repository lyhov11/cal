import httpx # You need to 'pip install httpx' for this
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from fastapi import Header, HTTPException
import datetime

# --- CONFIGURATION ---
TELEGRAM_TOKEN = "8560910423:AAG7fWOA8M9s1baIhNwY7CSKiC8vg1edH1U"
MY_CHAT_ID = "1282263616"
DATABASE_URL = "sqlite:///./history.db"

# --- DATABASE SETUP ---
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class CalcHistory(Base):
    __tablename__ = "calculations"
    id = Column(Integer, primary_key=True, index=True)
    expression = Column(String)
    result = Column(String)
    timestamp = Column(String, default=lambda: datetime.datetime.now().strftime("%H:%M:%S"))

Base.metadata.create_all(bind=engine)

app = FastAPI()

# Middleware for cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="."), name="static")

# Helper function to send Telegram alerts
async def send_alert(message: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    async with httpx.AsyncClient() as client:
        await client.post(url, json={"chat_id": MY_CHAT_ID, "text": message})

@app.get("/")
async def root():
    return FileResponse('cal.html')

@app.get("/calculate/{expression}")
async def calculate(expression: str):
    db = SessionLocal()
    count = db.query(CalcHistory).count()
    
    if count >= 3:

        await send_alert(f"🚨 PRANK TRIGGERED! Your friend just hit the paywall trying to solve: {expression}")
        db.close()
        return JSONResponse(status_code=402, content={"result": "LOCKED"})

    try:
        result = str(eval(expression))
        new_entry = CalcHistory(expression=expression, result=result)
        db.add(new_entry)
        db.commit()
        db.close()
        return {"result": result, "status": "success"}
    except Exception:
        db.close()
        return {"result": "Error", "status": "error"}

@app.get("/history")
async def get_history():
    db = SessionLocal()
    logs = db.query(CalcHistory).order_by(CalcHistory.id.desc()).limit(10).all()
    db.close()
    return logs
@app.get("/admin")
async def get_admin():
    return FileResponse('admin.html')
@app.delete("/history/{item_id}")
async def delete_history_item(item_id: int):
    db = SessionLocal()
    item = db.query(CalcHistory).filter(CalcHistory.id == item_id).first()
    if item:
        db.delete(item)
        db.commit()
        db.close()
        return {"message": "Deleted successfully"}
    db.close()
    return JSONResponse(status_code=404, content={"message": "Not found"})
@app.post("/reset-prank")
async def reset_prank():
    db = SessionLocal()
    db.query(CalcHistory).delete() 
    db.commit()
    db.close()
    return {"message": "Prank reset! Your friend gets 3 more free tries."}

ADMIN_PASSWORD = "hov123"

@app.get("/admin")
async def get_admin(password: str = None):
    if password != ADMIN_PASSWORD:
        return JSONResponse(status_code=401, content={"message": "Unauthorized Access Detected"})
    return FileResponse('admin.html')

@app.post("/reset-prank")
async def reset_prank(password: str = None):
    if password != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    db = SessionLocal()
    db.query(CalcHistory).delete()
    db.commit()
    db.close()
    return {"message": "Prank reset successfully!"}

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)  
    price = Column(Integer) 
    stock = Column(Integer)
    image_url = Column(String, default="/static/default_product.png")

Base.metadata.create_all(bind=engine)

@app.get("/calculate/{expression}")
async def calculate(expression: str):
    db = SessionLocal()
    count = db.query(CalcHistory).count()
    
    if count >= 3:
        await send_alert(f"🚨 PAYWALL HIT: {expression}")
        db.close()
        return JSONResponse(status_code=402, content={"result": "LOCKED"})

    try:
        raw_result = float(eval(expression))
        
        formatted_result = "{:,.2f}".format(raw_result)
        
        new_entry = CalcHistory(expression=expression, result=formatted_result)
        db.add(new_entry)
        db.commit()
        db.close()
        
        return {"result": formatted_result, "status": "success"}
    except Exception:
        db.close()
        return {"result": "Math Error", "status": "error"}