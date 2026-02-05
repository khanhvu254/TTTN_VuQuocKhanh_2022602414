const UI = {
    // Chuyển đổi trang
    showPage(pageId) {
        document.getElementById('home-page').classList.toggle('hidden', pageId !== 'home');
        document.getElementById('results-page').classList.toggle('hidden', pageId !== 'results');
    },

    // Trạng thái loading
    setLoading(isLoading) {
        document.getElementById('loader').classList.toggle('hidden', !isLoading);
        document.getElementById('results-grid').classList.toggle('hidden', isLoading);
    },

    // Render danh sách sản phẩm bằng Template
    renderGrid(items) {
        const grid = document.getElementById('results-grid');
        const template = document.getElementById('product-card-template');
        grid.innerHTML = ''; // Xóa sạch kết quả cũ

        items.forEach(item => {
            const clone = template.content.cloneNode(true);
            
            // Đổ dữ liệu vào card
            const img = clone.querySelector('.product-img');
            img.src = item.image_url;
            
            const scoreText = clone.querySelector('.match-score');
            scoreText.innerText = `${(item.score * 100).toFixed(0)}%`;

            // Gán sự kiện click
            clone.querySelector('.product-card').onclick = () => UI.openModal(item);
            
            grid.appendChild(clone);
        });
    },

    // Mở Modal chi tiết
    openModal(item) {
        const modalImg = document.getElementById('modal-img');
        modalImg.src = item.image_url;
        modalImg.style.imageRendering = "-webkit-optimize-contrast";
        
        document.getElementById('modal-title').innerText = item.display_name;
        
        // Tạo bảng thông tin 4 ô: Giới tính, Loại, Mùa, Sử dụng
        let detailsHtml = '<div class="grid grid-cols-2 gap-4 mt-6">';
        Object.entries(item.details).forEach(([key, value]) => {
            detailsHtml += `
                <div class="bg-gray-50 p-4 rounded-xl border border-gray-100 shadow-sm">
                    <p class="text-[10px] text-gray-400 uppercase font-black tracking-widest mb-1">${key}</p>
                    <p class="text-sm font-bold text-gray-800">${value}</p>
                </div>`;
        });
        detailsHtml += '</div>';
        
        document.getElementById('modal-cat').innerHTML = detailsHtml;
        
        // Hiển thị độ tin cậy AI
        document.getElementById('modal-score').innerHTML = `
            <div class="mt-8 flex items-center justify-between border-t pt-6 border-gray-100">
                <span class="text-gray-400 text-sm font-medium italic">Độ tin cậy của FashionAI</span>
                <span class="text-2xl font-black text-blue-600">${(item.score * 100).toFixed(1)}%</span>
            </div>`;
        
        document.getElementById('detail-modal').classList.remove('hidden');
    }
};

function closeModal() {
    document.getElementById('detail-modal').classList.add('hidden');
}