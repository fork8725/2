from fastapi import FastAPI, Depends, HTTPException, Request, Header
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Any
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.security import OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone

# Import models
from models import Base, User, CoreBusiness, ProductionOrder, BusinessOrderRelation

# Auth settings
SECRET_KEY = "change-this-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 8
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# Database setup (SQLite)
SQLALCHEMY_DATABASE_URL = "sqlite:///./app.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables
Base.metadata.create_all(bind=engine)

# Seed an admin user if none exists
with SessionLocal() as db:
    admin = db.query(User).filter(User.username == "admin").first()
    if not admin:
        hashed = pwd_context.hash("admin123")
        admin = User(username="admin", hashed_password=hashed, role="admin")
        db.add(admin)
        db.commit()

# Dependency

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Auth schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class UserRead(BaseModel):
    id: int
    username: str
    role: str
    class Config:
        from_attributes = True

# CoreBusiness schemas
class CoreBusinessCreate(BaseModel):
    business_id: str = Field(min_length=1, max_length=32)
    business_code: str = Field(min_length=1, max_length=36)
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None
    status: Literal['Active','Paused','Archived'] = 'Active'
    created_at: Optional[datetime] = None

class CoreBusinessRead(BaseModel):
    business_id: str
    business_code: str
    name: str
    description: Optional[str]
    status: str
    created_at: datetime
    class Config:
        from_attributes = True

# ProductionOrder schemas
class ProductionOrderCreate(BaseModel):
    order_id: str = Field(min_length=1, max_length=32)
    order_no: str = Field(min_length=1, max_length=36)
    product_code: str = Field(min_length=1, max_length=50)
    quantity: int = Field(ge=0)
    planned_start: Optional[datetime] = None
    planned_end: Optional[datetime] = None
    status: Literal['Planned','InProgress','Completed','Cancelled'] = 'Planned'

class ProductionOrderRead(BaseModel):
    order_id: str
    order_no: str
    product_code: str
    quantity: int
    planned_start: datetime
    planned_end: datetime
    status: str
    class Config:
        from_attributes = True

# BusinessOrderRelation schemas
class BusinessOrderRelationCreate(BaseModel):
    relation_id: str = Field(min_length=1, max_length=32)
    business_id: str = Field(min_length=1, max_length=32)
    order_id: str = Field(min_length=1, max_length=32)
    relation_note: Optional[str] = None
    created_at: Optional[datetime] = None

class BusinessOrderRelationRead(BaseModel):
    relation_id: str
    business_id: str
    order_id: str
    relation_note: Optional[str]
    created_at: datetime
    class Config:
        from_attributes = True

app = FastAPI()

# Mount static files and set up templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.get("/", response_model=dict)
async def root():
    return {"message": "Hello World"}

# Auth helpers
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> Any:
    token = (authorization or "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def require_admin(user: Any = Depends(get_current_user)) -> Any:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user

@app.post("/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token = create_access_token({"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/me", response_model=UserRead)
def me(current: User = Depends(get_current_user)):
    return current

# Dashboard route
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# CRUD for CoreBusiness
@app.post("/core-business", response_model=CoreBusinessRead, status_code=201)
def create_core_business(payload: CoreBusinessCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(CoreBusiness).filter(CoreBusiness.business_id == payload.business_id).first():
        raise HTTPException(status_code=400, detail="business_id already exists")
    if db.query(CoreBusiness).filter(CoreBusiness.business_code == payload.business_code).first():
        raise HTTPException(status_code=400, detail="business_code already exists")
    created_at = payload.created_at or datetime.now(timezone.utc)
    entity = CoreBusiness(
        business_id=payload.business_id,
        business_code=payload.business_code,
        name=payload.name,
        description=payload.description,
        status=payload.status,
        created_at=created_at,
    )
    db.add(entity)
    db.commit()
    db.refresh(entity)
    return entity

@app.get("/core-business", response_model=List[CoreBusinessRead])
def list_core_business(db: Session = Depends(get_db)):
    return db.query(CoreBusiness).order_by(CoreBusiness.created_at.desc()).all()

@app.get("/core-business/{business_id}", response_model=CoreBusinessRead)
def get_core_business(business_id: str, db: Session = Depends(get_db)):
    entity = db.query(CoreBusiness).filter(CoreBusiness.business_id == business_id).first()
    if not entity:
        raise HTTPException(status_code=404, detail="CoreBusiness not found")
    return entity

@app.delete("/core-business/{business_id}", status_code=204)
def delete_core_business(business_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    entity = db.query(CoreBusiness).filter(CoreBusiness.business_id == business_id).first()
    if not entity:
        raise HTTPException(status_code=404, detail="CoreBusiness not found")
    db.delete(entity)
    db.commit()
    return None

# CRUD for ProductionOrder
@app.post("/production-orders", response_model=ProductionOrderRead, status_code=201)
def create_production_order(payload: ProductionOrderCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(ProductionOrder).filter(ProductionOrder.order_id == payload.order_id).first():
        raise HTTPException(status_code=400, detail="order_id already exists")
    if db.query(ProductionOrder).filter(ProductionOrder.order_no == payload.order_no).first():
        raise HTTPException(status_code=400, detail="order_no already exists")
    planned_start = payload.planned_start or datetime.now(timezone.utc)
    planned_end = payload.planned_end or planned_start
    entity = ProductionOrder(
        order_id=payload.order_id,
        order_no=payload.order_no,
        product_code=payload.product_code,
        quantity=payload.quantity,
        planned_start=planned_start,
        planned_end=planned_end,
        status=payload.status,
    )
    db.add(entity)
    db.commit()
    db.refresh(entity)
    return entity

@app.get("/production-orders", response_model=List[ProductionOrderRead])
def list_production_orders(db: Session = Depends(get_db)):
    return db.query(ProductionOrder).order_by(ProductionOrder.planned_start.desc()).all()

@app.get("/production-orders/{order_id}", response_model=ProductionOrderRead)
def get_production_order(order_id: str, db: Session = Depends(get_db)):
    entity = db.query(ProductionOrder).filter(ProductionOrder.order_id == order_id).first()
    if not entity:
        raise HTTPException(status_code=404, detail="ProductionOrder not found")
    return entity

@app.delete("/production-orders/{order_id}", status_code=204)
def delete_production_order(order_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    entity = db.query(ProductionOrder).filter(ProductionOrder.order_id == order_id).first()
    if not entity:
        raise HTTPException(status_code=404, detail="ProductionOrder not found")
    db.delete(entity)
    db.commit()
    return None

# CRUD for BusinessOrderRelation (many-to-many)
@app.post("/business-order-relations", response_model=BusinessOrderRelationRead, status_code=201)
def create_business_order_relation(payload: BusinessOrderRelationCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(BusinessOrderRelation).filter(BusinessOrderRelation.relation_id == payload.relation_id).first():
        raise HTTPException(status_code=400, detail="relation_id already exists")
    # validate foreign keys
    if not db.query(CoreBusiness).filter(CoreBusiness.business_id == payload.business_id).first():
        raise HTTPException(status_code=400, detail="business_id not found")
    if not db.query(ProductionOrder).filter(ProductionOrder.order_id == payload.order_id).first():
        raise HTTPException(status_code=400, detail="order_id not found")
    created_at = payload.created_at or datetime.now(timezone.utc)
    entity = BusinessOrderRelation(
        relation_id=payload.relation_id,
        business_id=payload.business_id,
        order_id=payload.order_id,
        relation_note=payload.relation_note,
        created_at=created_at,
    )
    db.add(entity)
    db.commit()
    db.refresh(entity)
    return entity

@app.get("/business-order-relations", response_model=List[BusinessOrderRelationRead])
def list_business_order_relations(db: Session = Depends(get_db)):
    return db.query(BusinessOrderRelation).order_by(BusinessOrderRelation.created_at.desc()).all()

@app.get("/business-order-relations/{relation_id}", response_model=BusinessOrderRelationRead)
def get_business_order_relation(relation_id: str, db: Session = Depends(get_db)):
    entity = db.query(BusinessOrderRelation).filter(BusinessOrderRelation.relation_id == relation_id).first()
    if not entity:
        raise HTTPException(status_code=404, detail="BusinessOrderRelation not found")
    return entity

@app.delete("/business-order-relations/{relation_id}", status_code=204)
def delete_business_order_relation(relation_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    entity = db.query(BusinessOrderRelation).filter(BusinessOrderRelation.relation_id == relation_id).first()
    if not entity:
        raise HTTPException(status_code=404, detail="BusinessOrderRelation not found")
    db.delete(entity)
    db.commit()
    return None

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
