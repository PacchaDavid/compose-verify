from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

app = FastAPI(title="TestApp", version="1.0.0")

INVENTORY_URL = os.environ.get("INVENTORY_URL", "http://localhost:9999")


class Product(BaseModel):
    name: str
    price: float


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/products")
async def list_products():
    """Depends on inventory service via INVENTORY_URL env var."""
    import urllib.request
    try:
        req = urllib.request.Request(INVENTORY_URL, method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = resp.read().decode()
            return {"products": [data]}
    except Exception:
        raise HTTPException(status_code=500, detail="Inventory service unavailable")


@app.post("/products", status_code=201)
async def create_product(product: Product):
    """Depends on inventory service via INVENTORY_URL env var."""
    import urllib.request
    import json
    try:
        payload = json.dumps({"name": product.name, "price": product.price}).encode()
        req = urllib.request.Request(
            INVENTORY_URL, data=payload, method="POST",
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            return {"created": True, "status": resp.status}
    except Exception:
        raise HTTPException(status_code=500, detail="Inventory service unavailable")
