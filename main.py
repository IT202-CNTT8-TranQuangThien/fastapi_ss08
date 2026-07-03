from fastapi import FastAPI, HTTPException, status
app = FastAPI()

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



@app.get("/carriers", tags = ["Carriers"])
def get_carriers():
    if len(carriers) == 0:
        raise HTTPException(
            status_code=status.HTTP_200_OK,
            detail="Danh sách rỗng!"
        )
    return carriers


@app.get("/shipments", tags = ["Shipments"])
def get_shipments():
    if len(shipments) == 0:
        raise HTTPException(
            status_code=status.HTTP_200_OK,
            detail="Danh sách rỗng!"
        )
    return shipments


