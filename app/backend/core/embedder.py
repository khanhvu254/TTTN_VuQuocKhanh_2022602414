import faiss
import numpy as np
import os
import pandas as pd
import torch
import cv2
import glob
from transformers import CLIPModel, CLIPProcessor
from PIL import Image

class FashionSearcher:
    def __init__(self, model_path, index_path=None, csv_path=None):
        print(f"[*] Đang nạp FashionCLIP từ: {model_path}")
        self.model = CLIPModel.from_pretrained(model_path, local_files_only=True)
        self.processor = CLIPProcessor.from_pretrained(model_path, local_files_only=True)
        
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model.to(self.device)
        self.model.eval()
        
        self.db_image_paths = []
        self.metadata = {} # Lưu trữ thông tin chi tiết từ CSV
        self.index = faiss.IndexFlatIP(512)

        # 1. Nạp Index và danh sách file TXT (Đường dẫn ảnh)
        if index_path and os.path.exists(index_path):
            self.index = faiss.read_index(index_path)
            txt_path = index_path.replace(".index", ".txt")
            if os.path.exists(txt_path):
                with open(txt_path, "r", encoding="utf-8") as f:
                    self.db_image_paths = [line.strip() for line in f]
            print(f"→ Đã nạp Index sẵn có với {len(self.db_image_paths)} ảnh.")

        # 2. Nạp Metadata từ CSV (Nạp tất cả các cột cần thiết)
        if csv_path and os.path.exists(csv_path):
            print(f"[*] Đang nạp Metadata từ: {csv_path}")
            try:
                # Danh sách các cột quan trọng để hiển thị và lọc
                cols = ['id', 'gender', 'articleType', 'subCategory', 'season', 'usage', 'productDisplayName']
                df = pd.read_csv(csv_path, usecols=cols, on_bad_lines='skip')
                
                # Chuyển ID sang string để so khớp với tên file
                df['id'] = df['id'].astype(str)
                
                # Biến đổi dataframe thành Dictionary để truy xuất cực nhanh bằng ID
                # Cấu trúc: { "1525": {"gender": "Men", "usage": "Casual", ...}, ... }
                self.metadata = df.set_index('id').to_dict(orient='index')
                print(f"→ Đã nạp thành công metadata cho {len(self.metadata)} sản phẩm.")
            except Exception as e:
                print(f"[!] Lỗi khi nạp file CSV: {e}")

    def _extract_vector(self, outputs):
        if hasattr(outputs, 'image_embeds'): return outputs.image_embeds
        if hasattr(outputs, 'pooler_output'): return outputs.pooler_output
        if hasattr(outputs, 'text_embeds'): return outputs.text_embeds
        return outputs

    def add_to_index(self, folder_path, batch_size=32):
        all_paths = []
        for ext in ['*.jpg', '*.jpeg', '*.png', '*.webp']:
            all_paths.extend(glob.glob(os.path.join(folder_path, ext)))
        
        total = len(all_paths)
        if total == 0: return

        print(f"[*] Bắt đầu Indexing {total} ảnh...")
        for start in range(0, total, batch_size):
            end = min(start + batch_size, total)
            batch_paths = all_paths[start:end]
            imgs = []
            valid_batch_paths = []

            for p in batch_paths:
                try:
                    imgs.append(Image.open(p).convert("RGB"))
                    valid_batch_paths.append(p)
                except: continue

            if not imgs: continue
            inputs = self.processor(images=imgs, return_tensors="pt", padding=True).to(self.device)
            with torch.no_grad():
                outputs = self.model.get_image_features(**inputs)
            
            features = self._extract_vector(outputs).cpu().numpy().astype('float32')
            faiss.normalize_L2(features)
            self.index.add(features)
            self.db_image_paths.extend(valid_batch_paths)
            print(f"\r   [INDEXING] {len(self.db_image_paths)}/{total}", end="", flush=True)

    def save_index(self, path):
        faiss.write_index(self.index, path)
        txt_path = path.replace(".index", ".txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            for p in self.db_image_paths:
                f.write(p + "\n")

    def search_by_image(self, cv2_img, mode="full", k=5):
        img_rgb = cv2.cvtColor(cv2_img, cv2.COLOR_BGR2RGB)
        inputs = self.processor(images=Image.fromarray(img_rgb), return_tensors="pt").to(self.device)
        with torch.no_grad():
            outputs = self.model.get_image_features(**inputs)
        query_vec = self._extract_vector(outputs).cpu().numpy().astype('float32')
        return self._execute_search(query_vec, mode, k)

    def search_by_text(self, text_query, k=10):
        inputs = self.processor(text=[text_query], return_tensors="pt", padding=True).to(self.device)
        with torch.no_grad():
            outputs = self.model.get_text_features(**inputs)
        query_vec = self._extract_vector(outputs).cpu().numpy().astype('float32')
        return self._execute_search(query_vec, mode="full", k=k)

    def _execute_search(self, query_vec, mode, k):
        faiss.normalize_L2(query_vec)
        # Lấy top 200 kết quả thô để lọc metadata
        similarities, indices = self.index.search(query_vec, k * 20)

        category_map = {
            "top": ["Topwear", "Innerwear", "Apparel Set"],
            "bottom": ["Bottomwear", "Loungewear and Nightwear"],
            "full": ["Apparel Set", "Dress", "Sarees"]
        }
        allowed = category_map.get(mode, [])
        results = []

        for i in range(len(indices[0])):
            idx = indices[0][i]
            if idx == -1 or idx >= len(self.db_image_paths): continue

            path = self.db_image_paths[idx]
            # Lấy ID từ tên file (ví dụ: "1525.jpg" -> "1525")
            file_id = os.path.splitext(os.path.basename(path))[0]
            
            # Lấy thông tin chi tiết từ Metadata đã nạp
            info = self.metadata.get(file_id, {})
            sub_cat = info.get("subCategory", "Unknown")

            # Lọc theo vùng (Top/Bottom)
            if mode == "full" or not allowed or sub_cat in allowed:
                # Tạo bản sao kết quả và gộp dữ liệu CSV vào
                res_item = {
                    "image_path": path, 
                    "score": float(similarities[0][i]),
                }
                res_item.update(info) # Thêm gender, usage, season... vào res_item
                results.append(res_item)
            
            if len(results) >= k: break
        return results