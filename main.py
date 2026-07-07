"""
STT | Hành vi lỗi trong code hiện tại   | Hậu quả đối với Database MySQL                                                             | Cách khắc phục bằng SQLAlchemy
----|-----------------------------------|--------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------
1   | Thiếu lệnh xác thực lưu dữ liệu   | Dữ liệu chỉ nằm tạm thời trên bộ nhớ Session (trạng thái Pending), chưa ghi xuống đĩa      | Gọi phương thức db.commit() ngay sau db.add() để chính thức xác thực và lưu vĩnh viễn transaction.
    |                                   | cứng. Khi hàm kết thúc, phiên làm việc kết thúc và tự hủy (Rollback), dữ liệu biến mất.     |
----|-----------------------------------|--------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------
2   | Không giải phóng/đóng Session     | Kết nối chiếm dụng không được trả về Connection Pool. Gửi request liên tục sẽ gây cạn kiệt | Bao bọc logic trong khối lệnh try...finally và gọi db.close() tại tầng finally để luôn giải phóng kết nối.
    |                                   | tài nguyên kết nối của MySQL, sinh lỗi "Too many connections" và làm sập ứng dụng.          |
"""

from fastapi import FastAPI, status, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/ecommerce_db"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ProductModel(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    price = Column(Float, nullable=False)

class ProductCreate(BaseModel):
    sku: str
    name: str
    price: float

app = FastAPI()

@app.post("/products", status_code=status.HTTP_201_CREATED)
def create_product(product: ProductCreate):
    db = SessionLocal()
    try:
        existing_product = db.query(ProductModel).filter(ProductModel.sku == product.sku).first()
        if existing_product:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="Mã SKU sản phẩm này đã tồn tại trong hệ thống"
            )

        new_product = ProductModel(
            sku=product.sku,
            name=product.name,
            price=product.price
        )
        db.add(new_product)     
        db.commit()            
        db.refresh(new_product) 
        
        return {
            "message": "Product created successfully", 
            "data": {
                "id": new_product.id,
                "sku": new_product.sku, 
                "name": new_product.name,
                "price": new_product.price
            }
        }
    except Exception as e:
        db.rollback() 
        raise e
    finally:
        db.close()         