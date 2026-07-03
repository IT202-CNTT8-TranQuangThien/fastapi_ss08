import re
from fastapi import FastAPI, HTTPException, status, Query
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from enum import Enum

app = FastAPI(
    title="Asset & Allocation Management API",
    description="Hệ thống quản lý tài sản thiết bị và cấp phát phần cứng công ty (FastAPI)",
    version="1.0.0"
)

assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]

class AssetStatus(str, Enum):
    READY = "READY"
    ALLOCATED = "ALLOCATED"
    REPAIRING = "REPAIRING"
    SCRAPPED = "SCRAPPED"

class AssetCreate(BaseModel):
    serial_number: str = Field(..., description="Mã serial duy nhất của thiết bị")
    model: str = Field(..., min_length=2, max_length=255, description="Model thiết bị, độ dài từ 2 đến 255 ký tự")
    stock_available: int = Field(..., ge=0, description="Số lượng tồn kho khả dụng thực tế (phải >= 0)")
    status: AssetStatus = Field(..., description="Trạng thái hiện tại của thiết bị")

    @field_validator("serial_number", "model")
    @classmethod
    def check_not_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Trường thông tin này không được phép để trống hoặc chỉ chứa khoảng trắng.")
        return value.strip()

class AssetUpdate(BaseModel):
    serial_number: Optional[str] = Field(None, description="Cập nhật mã serial mới")
    model: Optional[str] = Field(None, min_length=2, max_length=255, description="Cập nhật model mới")
    stock_available: Optional[int] = Field(None, ge=0, description="Cập nhật tồn kho khả dụng mới")
    status: Optional[AssetStatus] = Field(None, description="Cập nhật trạng thái mới")

    @field_validator("serial_number", "model")
    @classmethod
    def check_not_empty(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not value.strip():
            raise ValueError("Trường thông tin này không được phép để trống hoặc chỉ chứa khoảng trắng.")
        return value.strip() if value is not None else None

class AllocationCreate(BaseModel):
    asset_id: int = Field(..., description="ID của thiết bị cần cấp phát")
    employee_email: str = Field(..., description="Email của nhân viên nhận cấp phát")
    allocated_quantity: int = Field(..., gt=0, description="Số lượng thiết bị yêu cầu cấp phát (phải > 0)")
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="Ngày bắt đầu bàn giao (YYYY-MM-DD)")
    duration_months: int = Field(..., ge=1, le=12, description="Thời gian cho mượn thiết bị (1 đến 12 tháng)")

    @field_validator("employee_email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        email_regex = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        if not re.match(email_regex, value.strip()):
            raise ValueError("Địa chỉ email không đúng định dạng.")
        return value.strip()

@app.post("/assets", response_model=dict, status_code=status.HTTP_201_CREATED, tags=["Assets"])
def create_asset(asset_in: AssetCreate):
    for a in assets:
        if a["serial_number"].upper() == asset_in.serial_number.upper():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Serial number '{asset_in.serial_number}' đã tồn tại trong hệ thống."
            )
            
    new_id = max([a["id"] for a in assets], default=0) + 1
    new_asset = {
        "id": new_id,
        "serial_number": asset_in.serial_number,
        "model": asset_in.model,
        "stock_available": asset_in.stock_available,
        "status": asset_in.status.value
    }
    assets.append(new_asset)
    return new_asset

@app.get("/assets", response_model=List[dict], tags=["Assets"])
def get_assets(
    keyword: Optional[str] = Query(None, description="Tìm kiếm theo serial_number hoặc model (không phân biệt chữ hoa thường)"),
    status: Optional[AssetStatus] = Query(None, description="Lọc theo trạng thái hiện tại của thiết bị phần cứng"),
    min_stock: Optional[int] = Query(None, description="Chỉ hiển thị các thiết bị có tồn kho thực tế >= giá trị này")
):
    result = assets.copy()
    
    if keyword:
        kw = keyword.lower()
        result = [
            a for a in result
            if kw in a["serial_number"].lower() or kw in a["model"].lower()
        ]
        
    if status:
        result = [a for a in result if a["status"] == status.value]
        
    if min_stock is not None:
        result = [a for a in result if a["stock_available"] >= min_stock]
        
    return result

@app.get("/assets/{asset_id}", response_model=dict, tags=["Assets"])
def get_asset_detail(asset_id: int):
    for a in assets:
        if a["id"] == asset_id:
            return a
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Asset not found"
    )

@app.put("/assets/{asset_id}", response_model=dict, tags=["Assets"])
def update_asset(asset_id: int, asset_in: AssetUpdate):
    target_asset = None
    for a in assets:
        if a["id"] == asset_id:
            target_asset = a
            break
            
    if not target_asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Asset not found"
        )
        
    if asset_in.serial_number is not None:
        for a in assets:
            if a["id"] != asset_id and a["serial_number"].upper() == asset_in.serial_number.upper():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Serial number '{asset_in.serial_number}' đã tồn tại ở thiết bị khác."
                )
        target_asset["serial_number"] = asset_in.serial_number
        
    if asset_in.model is not None:
        target_asset["model"] = asset_in.model
        
    if asset_in.stock_available is not None:
        target_asset["stock_available"] = asset_in.stock_available
        
    if asset_in.status is not None:
        target_asset["status"] = asset_in.status.value
        
    return target_asset

@app.delete("/assets/{asset_id}", response_model=dict, tags=["Assets"])
def delete_asset(asset_id: int):
    for idx, a in enumerate(assets):
        if a["id"] == asset_id:
            deleted_asset = assets.pop(idx)
            return {
                "message": "Xóa tài sản thiết bị khỏi hệ thống thành công.",
                "deleted_asset": deleted_asset
            }
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Asset not found"
    )

@app.post("/allocations", response_model=dict, status_code=status.HTTP_201_CREATED, tags=["Allocations"])
def create_allocation(alloc_in: AllocationCreate):
    asset = None
    for a in assets:
        if a["id"] == alloc_in.asset_id:
            asset = a
            break
            
    if not asset:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Thiết bị với id={alloc_in.asset_id} không tồn tại trong danh mục thiết bị công ty."
        )
        
    if asset["status"] != AssetStatus.READY.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Thiết bị '{asset['model']}' không ở trạng thái READY để cấp phát (Trạng thái hiện tại: {asset['status']})."
        )
        
    if alloc_in.allocated_quantity > asset["stock_available"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Số lượng thiết bị yêu cầu cấp phát ({alloc_in.allocated_quantity}) vượt quá số lượng tồn kho khả dụng thực tế ({asset['stock_available']}) của tài sản '{asset['model']}'."
        )
        
    asset["stock_available"] -= alloc_in.allocated_quantity
    
    if asset["stock_available"] == 0:
        asset["status"] = AssetStatus.ALLOCATED.value
        
    new_id = max([al["id"] for al in allocations], default=0) + 1
    new_allocation = {
        "id": new_id,
        "asset_id": alloc_in.asset_id,
        "employee_email": alloc_in.employee_email,
        "allocated_quantity": alloc_in.allocated_quantity,
        "start_date": alloc_in.start_date,
        "duration_months": alloc_in.duration_months
    }
    allocations.append(new_allocation)
    return new_allocation

@app.get("/allocations", response_model=List[dict], tags=["Allocations"])
def get_allocations():
    return allocations
