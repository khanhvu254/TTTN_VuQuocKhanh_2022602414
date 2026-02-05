import cv2
import torch
import numpy as np
import os
from datetime import datetime # Thêm để tạo ID thời gian
from detectron2.config import get_cfg
from detectron2 import model_zoo
from detectron2.engine import DefaultPredictor

class FashionSegmenter:
    def __init__(self, threshold=0.7):
        self.cfg = get_cfg()
        self.cfg.MODEL.DEVICE = "cpu" 
        self.cfg.merge_from_file(model_zoo.get_config_file("COCO-InstanceSegmentation/mask_rcnn_R_50_FPN_3x.yaml"))
        self.cfg.MODEL.ROI_HEADS.SCORE_THRESH_TEST = threshold
        self.cfg.MODEL.WEIGHTS = model_zoo.get_checkpoint_url("COCO-InstanceSegmentation/mask_rcnn_R_50_FPN_3x.yaml")
        self.predictor = DefaultPredictor(self.cfg)

    def process_image(self, image_path, output_root):
        # 1. Đọc ảnh
        img = cv2.imread(image_path)
        if img is None:
            print(f"Lỗi: Không tìm thấy ảnh tại {image_path}")
            return []

        # 2. Tạo ID duy nhất cho phiên làm việc này dựa trên thời gian
        # Ví dụ: session_20240520_153045
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.join(output_root, f"run_{session_id}")
        os.makedirs(output_dir, exist_ok=True)

        # 3. Chạy dự đoán
        outputs = self.predictor(img)
        instances = outputs["instances"].to("cpu")
        person_ids = (instances.pred_classes == 0).nonzero(as_tuple=True)[0]
        
        results = []
        if len(person_ids) > 0:
            all_masks = instances.pred_masks.numpy()
            all_boxes = instances.pred_boxes.tensor.numpy()

            for i, p_idx in enumerate(person_ids):
                idx = p_idx.item()
                mask = all_masks[idx]
                box = all_boxes[idx]

                person_only = np.where(mask[:, :, None], img, 0).astype(np.uint8)

                x1, y1, x2, y2 = box.astype(int)
                margin = 10
                y1, y2 = max(0, y1 - margin), min(img.shape[0], y2 + margin)
                x1, x2 = max(0, x1 - margin), min(img.shape[1], x2 + margin)

                full_body = person_only[y1:y2, x1:x2]
                
                # Chia vùng
                h_crop = full_body.shape[0]
                top_part = full_body[0:int(h_crop * 0.6), :]
                bottom_part = full_body[int(h_crop * 0.4):, :]

                # Đặt tên file có chứa session_id để cực kỳ an toàn
                base_name = f"person_{i}"
                paths = {
                    "full": os.path.join(output_dir, f"{base_name}_full.jpg"),
                    "top": os.path.join(output_dir, f"{base_name}_top.jpg"),
                    "bottom": os.path.join(output_dir, f"{base_name}_bottom.jpg")
                }

                cv2.imwrite(paths["full"], full_body)
                cv2.imwrite(paths["top"], top_part)
                cv2.imwrite(paths["bottom"], bottom_part)

                results.append(paths)
            
            print(f"--- Đã xong! Toàn bộ ảnh lưu tại: {output_dir} ---")
        else:
            print("Không tìm thấy người nào.")
            
        return results

# --- CHẠY THỬ ---
if __name__ == "__main__":
    segmenter = FashionSegmenter(threshold=0.7)
    # mỗi lần chạy nó sẽ tự tạo folder 'run_2024...' bên trong
    path = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/test/testImg/anh6.webp"
    output = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/test/segment"
    
    segmenter.process_image(path, output)