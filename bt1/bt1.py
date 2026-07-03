from fastapi import FastAPI, HTTPException, status, Query
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from enum import Enum

app = FastAPI(
    title="Carrier & Shipment Management API",
    description="Hệ thống quản lý đối tác vận chuyển và chuyến giao hàng (FastAPI)",
    version="1.0.0"
)

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

class CarrierStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"

class ShiftEnum(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    NIGHT = "NIGHT"

class CarrierCreate(BaseModel):
    code: str = Field(..., description="Mã đối tác (phải là duy nhất, không trùng lặp)")
    name: str = Field(..., min_length=3, description="Tên đối tác (không được để trống, tối thiểu 3 ký tự)")
    max_weight_capacity: int = Field(..., gt=0, description="Khả năng chịu tải tối đa (số nguyên lớn hơn 0)")
    status: CarrierStatus = Field(..., description="Trạng thái hoạt động (ACTIVE, INACTIVE, SUSPENDED)")

    @field_validator("code", "name")
    @classmethod
    def check_not_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Không được phép để trống hoặc chỉ chứa khoảng trắng.")
        return value.strip()

class CarrierUpdate(BaseModel):
    code: Optional[str] = Field(None, description="Mã đối tác mới (nếu muốn cập nhật)")
    name: Optional[str] = Field(None, min_length=3, description="Tên đối tác mới (nếu muốn cập nhật)")
    max_weight_capacity: Optional[int] = Field(None, gt=0, description="Khả năng tải tối đa mới (nếu muốn cập nhật)")
    status: Optional[CarrierStatus] = Field(None, description="Trạng thái hoạt động mới (nếu muốn cập nhật)")

    @field_validator("code", "name")
    @classmethod
    def check_not_empty(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not value.strip():
            raise ValueError("Không được phép để trống hoặc chỉ chứa khoảng trắng.")
        return value.strip() if value is not None else None

class ShipmentCreate(BaseModel):
    carrier_id: int = Field(..., description="ID của đối tác vận chuyển")
    order_reference: str = Field(..., description="Mã tham chiếu đơn hàng")
    total_weight: int = Field(..., gt=0, description="Tổng khối lượng chuyến hàng (phải lớn hơn 0)")
    dispatch_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="Ngày điều phối (định dạng YYYY-MM-DD)")
    shift: ShiftEnum = Field(..., description="Ca làm việc (MORNING, AFTERNOON, NIGHT)")

    @field_validator("order_reference")
    @classmethod
    def check_order_ref(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Mã tham chiếu đơn hàng không được để trống.")
        return value.strip()

@app.post("/carriers", response_model=dict, status_code=status.HTTP_201_CREATED, tags=["Carriers"])
def create_carrier(carrier_in: CarrierCreate):
    for c in carriers:
        if c["code"].upper() == carrier_in.code.upper():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Mã đối tác '{carrier_in.code}' đã tồn tại trong hệ thống."
            )
    
    new_id = max([c["id"] for c in carriers], default=0) + 1
    
    new_carrier = {
        "id": new_id,
        "code": carrier_in.code,
        "name": carrier_in.name,
        "max_weight_capacity": carrier_in.max_weight_capacity,
        "status": carrier_in.status.value
    }
    
    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers", response_model=List[dict], tags=["Carriers"])
def get_carriers(
    keyword: Optional[str] = Query(None, description="Tìm kiếm không phân biệt hoa thường theo code hoặc name"),
    status: Optional[CarrierStatus] = Query(None, description="Lọc chính xác theo trạng thái hoạt động"),
    min_weight: Optional[int] = Query(None, description="Lọc đối tác có năng lực vận chuyển tối đa từ mức này trở lên")
):
    result = carriers.copy()
    
    if keyword:
        kw = keyword.lower()
        result = [
            c for c in result 
            if kw in c["code"].lower() or kw in c["name"].lower()
        ]
        
    if status:
        result = [c for c in result if c["status"] == status.value]
        
    if min_weight is not None:
        result = [c for c in result if c["max_weight_capacity"] >= min_weight]
        
    return result

@app.get("/carriers/{carrier_id}", response_model=dict, tags=["Carriers"])
def get_carrier_detail(carrier_id: int):
    for c in carriers:
        if c["id"] == carrier_id:
            return c
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Carrier not found"
    )

@app.put("/carriers/{carrier_id}", response_model=dict, tags=["Carriers"])
def update_carrier(carrier_id: int, carrier_in: CarrierUpdate):
    target_carrier = None
    for c in carriers:
        if c["id"] == carrier_id:
            target_carrier = c
            break
            
    if not target_carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found"
        )
        
    if carrier_in.code is not None:
        for c in carriers:
            if c["id"] != carrier_id and c["code"].upper() == carrier_in.code.upper():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Mã đối tác '{carrier_in.code}' đã tồn tại ở đối tác khác."
                )
        target_carrier["code"] = carrier_in.code
        
    if carrier_in.name is not None:
        target_carrier["name"] = carrier_in.name
    if carrier_in.max_weight_capacity is not None:
        target_carrier["max_weight_capacity"] = carrier_in.max_weight_capacity
    if carrier_in.status is not None:
        target_carrier["status"] = carrier_in.status.value
        
    return target_carrier

@app.delete("/carriers/{carrier_id}", response_model=dict, tags=["Carriers"])
def delete_carrier(carrier_id: int):
    for idx, c in enumerate(carriers):
        if c["id"] == carrier_id:
            deleted_carrier = carriers.pop(idx)
            return {
                "message": "Xóa đối tác vận chuyển thành công.",
                "deleted_carrier": deleted_carrier
            }
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Carrier not found"
    )

@app.post("/shipments", response_model=dict, status_code=status.HTTP_201_CREATED, tags=["Shipments"])
def create_shipment(shipment_in: ShipmentCreate):
    carrier = None
    for c in carriers:
        if c["id"] == shipment_in.carrier_id:
            carrier = c
            break
            
    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Carrier với id={shipment_in.carrier_id} không tồn tại trong hệ thống."
        )
        
    if carrier["status"] != CarrierStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Đối tác '{carrier['name']}' hiện đang ở trạng thái '{carrier['status']}' và không thể nhận chuyến hàng."
        )
        
    if shipment_in.total_weight <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Khối lượng chuyến hàng phải lớn hơn 0."
        )
        
    if shipment_in.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Khối lượng chuyến hàng ({shipment_in.total_weight} kg) vượt quá năng lực vận chuyển tối đa của đối tác '{carrier['name']}' ({carrier['max_weight_capacity']} kg)."
        )
        
    for s in shipments:
        if (
            s["carrier_id"] == shipment_in.carrier_id and
            s["dispatch_date"] == shipment_in.dispatch_date and
            s["shift"] == shipment_in.shift.value
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Đối tác '{carrier['name']}' đã được xếp lịch điều phối vào ngày {shipment_in.dispatch_date} ở ca {shipment_in.shift.value}."
            )
            
    new_id = max([s["id"] for s in shipments], default=0) + 1
    
    new_shipment = {
        "id": new_id,
        "carrier_id": shipment_in.carrier_id,
        "order_reference": shipment_in.order_reference,
        "total_weight": shipment_in.total_weight,
        "dispatch_date": shipment_in.dispatch_date,
        "shift": shipment_in.shift.value
    }
    
    shipments.append(new_shipment)
    return new_shipment

@app.get("/shipments", response_model=List[dict], tags=["Shipments"])
def get_shipments():
    return shipments
