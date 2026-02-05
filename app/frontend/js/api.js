const BACKEND_URL = "http://localhost:8000";

const ApiService = {
    async searchByText(query) {
        const response = await fetch(`${BACKEND_URL}/search-text?query=${encodeURIComponent(query)}`);
        return await response.json();
    },

    // Sửa lại để nhận được Blob từ Cropper
    async searchByImage(imageSource) {
        const formData = new FormData();
        // Nếu là Blob (từ cropper), ta đặt tên file ảo là cropped.jpg
        const fileToUpload = imageSource instanceof Blob ? imageSource : imageSource;
        formData.append('file', fileToUpload, 'search_image.jpg');

        const response = await fetch(`${BACKEND_URL}/search-image`, {
            method: 'POST',
            body: formData
        });
        return await response.json();
    }
};