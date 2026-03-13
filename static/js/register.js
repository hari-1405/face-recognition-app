const photoInput = document.getElementById("photo");
const previewImg = document.getElementById("photoPreview");
const previewText = document.getElementById("previewText");
const resetBtn = document.getElementById("resetBtn");

function resetPreview() {
    previewImg.src = "";
    previewImg.style.display = "none";
    previewText.style.display = "block";
}

photoInput.addEventListener("change", () => {
    const file = photoInput.files && photoInput.files[0];
    if (!file) {
        resetPreview();
        return;
    }

    const allowed = ["image/jpeg", "image/png", "image/jpg"];
    if (!allowed.includes(file.type)) {
        alert("Please upload only JPG or PNG photo.");
        photoInput.value = "";
        resetPreview();
        return;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
        previewImg.src = e.target.result;
        previewImg.style.display = "block";
        previewText.style.display = "none";
    };
    reader.readAsDataURL(file);
});

resetBtn.addEventListener("click", () => {
    resetPreview();
});