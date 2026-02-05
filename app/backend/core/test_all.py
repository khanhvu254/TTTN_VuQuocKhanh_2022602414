import os
import cv2
from segmenter import FashionSegmenter
from embedder import FashionSearcher

# --- CẤU HÌNH ĐƯỜNG DẪN ---
# Mask R-CNN trong code của ông đang dùng URL tự động, nên để threshold ở đây
SEG_THRESHOLD = 0.7 
MODEL_CLIP = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/ai_models/fashion-clip"
DB_IMAGE_DIR = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/database/products/images" 
INDEX_PATH = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/database/fashion.index"
CSV_PATH = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/database/products/styles.csv"
INPUT_IMG = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/test/testImg/anh3.jfif"
DEBUG_ROOT = "D:/git/TTTN_VuQuocKhanh_2022602414/app/backend/test/output"

def main():
    # 1. KHỞI TẠO
    # Lưu ý: FashionSegmenter của ông nhận threshold, không nhận path trong __init__
    seg = FashionSegmenter(threshold=SEG_THRESHOLD)
    searcher = FashionSearcher(MODEL_CLIP, index_path=INDEX_PATH, csv_path=CSV_PATH)

    # --- TỰ ĐỘNG TẠO INDEX (Nếu db_image_paths trống) ---
    if len(searcher.db_image_paths) == 0:
        print("\n[!] Index trống. Đang tiến hành quét 44k ảnh database...")
        searcher.add_to_index(DB_IMAGE_DIR) 
        searcher.save_index(INDEX_PATH)
        print(f"✅ Đã tạo Index thành công!")

    # 2. CHẠY MASK R-CNN (Tách người + Chia vùng)
    print(f"\n[*] Đang phân tích ảnh: {os.path.basename(INPUT_IMG)}")
    
    # Hàm này của ông sẽ tạo folder run_... và lưu ảnh crop vào đó
    detections = seg.process_image(INPUT_IMG, DEBUG_ROOT) 

    if not detections:
        print("[-] Mask R-CNN không tìm thấy đối tượng người nào!")
        return

    print("\n" + "═" * 60)
    print("                KẾT QUẢ TÌM KIẾM ỐNG KÍNH                ")
    print("═" * 60)

    # 3. DUYỆT QUA TỪNG NGƯỜI VÀ TỪNG VÙNG (TOP/BOTTOM/FULL)
    for i, person_paths in enumerate(detections):
        print(f"\n--- Đang xử lý người thứ {i} ---")
        
        for mode, crop_path in person_paths.items():
            # Đọc ảnh crop đã được Mask R-CNN tách nền (đen)
            crop_img = cv2.imread(crop_path)
            if crop_img is None: continue

            print(f"🔍 Tìm kiếm cho vùng: **{mode.upper()}**")
            
            # Gọi Searcher (Sử dụng logic lọc Metadata CSV dựa trên mode)
            matches = searcher.search_by_image(crop_img, mode=mode, k=3)

            if not matches:
                print(f"   ⚠️ Không tìm thấy sản phẩm {mode} phù hợp trong CSV.")
                continue

            for rank, res in enumerate(matches, 1):
                name = os.path.basename(res["image_path"])
                score = res["score"]
                cat = res.get("category", "Unknown")

                print(f"   Top {rank} : {name} | Sim: {score:.4f} | Cat: {cat}")

                # Lưu ảnh kết quả tìm được vào cùng folder run_... để dễ đối chiếu
                match_img = cv2.imread(res["image_path"])
                if match_img is not None:
                    # Lấy thư mục chứa ảnh crop để lưu kết quả vào đó luôn
                    save_dir = os.path.dirname(crop_path)
                    match_save_path = os.path.join(save_dir, f"result_{mode}_top{rank}.jpg")
                    cv2.imwrite(match_save_path, match_img)

    print("\n" + "═" * 70)
    print(f"HOÀN TẤT! Kiểm tra các ảnh 'result_...' trong folder run_... tại:")
    print(DEBUG_ROOT)
    print("═" * 70)

if __name__ == "__main__":
    main()