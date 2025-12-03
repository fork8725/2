# // filepath: c:\Users\W\Desktop\py\6\models.py
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, CheckConstraint, ForeignKey
from sqlalchemy.orm import declarative_base

Base = declarative_base()

# Keep User for authentication
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")

# Core Business table (核心业务表)
class CoreBusiness(Base):
    __tablename__ = "core_business"
    business_id = Column(String(32), primary_key=True, nullable=False, unique=True)
    business_code = Column(String(36), nullable=False, unique=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(20), nullable=False, default="Active")
    created_at = Column(TIMESTAMP, nullable=False)

    __table_args__ = (
        CheckConstraint("status IN ('Active','Paused','Archived')", name="chk_core_business_status"),
    )

# Production Order table (生产订单表)
class ProductionOrder(Base):
    __tablename__ = "production_order"
    order_id = Column(String(32), primary_key=True, nullable=False, unique=True)
    order_no = Column(String(36), nullable=False, unique=True)
    product_code = Column(String(50), nullable=False)
    quantity = Column(Integer, nullable=False)
    planned_start = Column(TIMESTAMP, nullable=False)
    planned_end = Column(TIMESTAMP, nullable=False)
    status = Column(String(20), nullable=False, default="Planned")

    __table_args__ = (
        CheckConstraint("status IN ('Planned','InProgress','Completed','Cancelled')", name="chk_production_order_status"),
        CheckConstraint("quantity >= 0", name="chk_quantity_nonnegative"),
    )

# Many-to-many association table linking CoreBusiness and ProductionOrder (多对多关联表)
class BusinessOrderRelation(Base):
    __tablename__ = "business_order_relation"
    relation_id = Column(String(32), primary_key=True, nullable=False, unique=True)
    business_id = Column(String(32), ForeignKey("core_business.business_id"), nullable=False)
    order_id = Column(String(32), ForeignKey("production_order.order_id"), nullable=False)
    relation_note = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, nullable=False)
