let currentCropper = null;

function goToHome() {
    UI.showPage('home');
    document.getElementById('home-search-input').value = "";
}

// Xử lý Text Search
async function onSearchText(source) {
    const inputId = source === 'home' ? 'home-search-input' : 'results-search-input';
    const query = document.getElementById(inputId).value;
    if (!query) return;

    UI.showPage('results');
    UI.setLoading(true);

    try {
        const data = await ApiService.searchByText(query);
        UI.renderGrid(data.data);
    } catch (e) {
        alert("Lỗi kết nối server!");
    } finally {
        UI.setLoading(false);
    }
}

// HÀM DÙNG CHUNG: Xử lý khi chọn file từ bất kỳ nút camera nào
function handleFileUpload(input) {
    const file = input.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = function(event) {
        const imgElement = document.getElementById('image-to-crop');
        imgElement.src = event.target.result;
        
        // Hiện modal cắt ảnh
        document.getElementById('crop-modal').classList.remove('hidden');

        // Khởi tạo/Cập nhật Cropper.js
        if (currentCropper) currentCropper.destroy();
        currentCropper = new Cropper(imgElement, {
            viewMode: 1,
            autoCropArea: 0.8,
            movable: true,
            zoomable: true,
            scalable: true,
            responsive: true
        });
    };
    reader.readAsDataURL(file);
}

// Đóng modal cắt ảnh và dọn dẹp
function closeCropModal() {
    document.getElementById('crop-modal').classList.add('hidden');
    // Reset cả 2 input để có thể chọn lại ảnh cũ nếu muốn
    document.getElementById('home-file-input').value = "";
    document.getElementById('results-file-input').value = "";
    if (currentCropper) {
        currentCropper.destroy();
        currentCropper = null;
    }
}

// Thực thi tìm kiếm sau khi cắt (Nút "Tìm ngay")
async function executeSearchWithCrop() {
    if (!currentCropper) return;

    currentCropper.getCroppedCanvas({
        maxWidth: 800,
        maxHeight: 800
    }).toBlob(async (blob) => {
        closeCropModal();
        UI.showPage('results');
        UI.setLoading(true);

        try {
            const data = await ApiService.searchByImage(blob);
            if (data.status === "success" && data.data.length > 0) {
                let allResults = [];
                // Gom matches từ mọi segment (áo, quần...) của tất cả người được detect
                data.data.forEach(p => p.segments.forEach(s => {
                    allResults = [...allResults, ...s.matches];
                }));

                // Lọc trùng ID và sắp xếp theo score cao nhất
                const uniqueResults = Array.from(new Set(allResults.map(a => a.id)))
                    .map(id => allResults.find(a => a.id === id))
                    .sort((a, b) => b.score - a.score);

                // Hiển thị 10 sản phẩm tốt nhất
                UI.renderGrid(uniqueResults.slice(0, 10));
                document.getElementById('results-search-input').value = "Kết quả tìm kiếm bằng hình ảnh";
            } else {
                alert("Không tìm thấy sản phẩm phù hợp trong vùng này!");
            }
        } catch (e) {
            alert("Lỗi server khi xử lý ảnh!");
        } finally {
            UI.setLoading(false);
        }
    }, 'image/jpeg', 0.9);
}

// Event Listeners cho phím Enter
document.getElementById('home-search-input').addEventListener('keypress', (e) => e.key === 'Enter' && onSearchText('home'));
document.getElementById('results-search-input').addEventListener('keypress', (e) => e.key === 'Enter' && onSearchText('results'));