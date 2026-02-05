from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import os
import cv2
import uuid
from core.segmenter import FashionSegmenter
from core.embedder import FashionSearcher

# --- CẤU HÌNH ---
MODEL_CLIP = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/ai_models/fashion-clip"
DB_IMAGE_DIR = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/database/products/images"
INDEX_PATH = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/database/fashion.index"
CSV_PATH = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/database/products/styles.csv"
UPLOAD_DIR = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/uploads"

# --- BỘ LỌC VÀ DỊCH THUẬT ---
EXCLUDED_CATEGORIES = ["Innerwear", "Underwear", "Socks", "Nightwear", "Loungewear", "Bath Robes", "Briefs"]

V_MAP = {
    "Men": "Nam", "Women": "Nữ", "Boys": "Bé trai", "Girls": "Bé gái", "Unisex": "Cả nam và nữ",
    "Summer": "Mùa hè", "Fall": "Mùa thu", "Winter": "Mùa đông", "Spring": "Mùa xuân",
    "Casual": "Thường ngày", "Ethnic": "Truyền thống", "Formal": "Trang trọng", 
    "Sports": "Thể thao", "Smart Casual": "Thanh lịch", "Party": "Tiệc tùng", "Travel": "Du lịch"
}

def translate_vn(text):
    if not text or str(text) == 'nan' or text == "N/A": 
        return "Không xác định"
    return V_MAP.get(text, text)

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

app.mount("/products", StaticFiles(directory=DB_IMAGE_DIR), name="products")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

seg_model = FashionSegmenter(threshold=0.7)
search_model = FashionSearcher(MODEL_CLIP, index_path=INDEX_PATH, csv_path=CSV_PATH)

def format_matches(matches):
    results = []
    for m in matches:
        if m.get("subCategory") in EXCLUDED_CATEGORIES:
            continue
        img_name = os.path.basename(m["image_path"])
        results.append({
            "id": img_name.split('.')[0],
            "image_url": f"http://localhost:8000/products/{img_name}",
            "score": round(float(m["score"]), 4),
            "display_name": m.get("productDisplayName", "Sản phẩm thời trang"),
            "details": {
                "Giới tính": translate_vn(m.get("gender")),
                "Loại sản phẩm": translate_vn(m.get("articleType")),
                "Mùa": translate_vn(m.get("season")),
                "Cách sử dụng": translate_vn(m.get("usage"))
            }
        })
    return results

# --- ENDPOINTS ---

@app.post("/search-image")
async def api_search_image(file: UploadFile = File(...)):
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filename = f"{uuid.uuid4()}_{file.filename}"
    save_path = os.path.join(UPLOAD_DIR, filename)
    with open(save_path, "wb") as f:
        f.write(await file.read())

    detections = seg_model.process_image(save_path, UPLOAD_DIR)
    if not detections: return {"status": "error", "message": "No person detected"}

    final_results = []
    for i, person_paths in enumerate(detections):
        person_res = {"person_id": i, "segments": []} 
        for mode, crop_path in person_paths.items():
            crop_img = cv2.imread(crop_path)
            if crop_img is None: continue
            
            # Tăng k lên 30 để sau khi lọc EXCLUDED vẫn còn đủ 10 cái tốt nhất
            matches = search_model.search_by_image(crop_img, mode=mode, k=30)
            
            person_res["segments"].append({
                "mode": mode,
                "crop_url": f"http://localhost:8000/uploads/{os.path.basename(os.path.dirname(crop_path))}/{os.path.basename(crop_path)}",
                "matches": format_matches(matches)[:10] # CHỈ LẤY TOP 10
            })
        final_results.append(person_res)
    return {"status": "success", "data": final_results}

@app.get("/search-text")
async def api_search_text(query: str):
    try:
        matches = search_model.search_by_text(query, k=30)
        return {"status": "success", "data": format_matches(matches)[:10]} # CHỈ LẤY TOP 10
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)