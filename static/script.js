const fileInput = document.getElementById("fileInput");

const browseButton = document.getElementById("browseButton");

const dropZone = document.getElementById("dropZone");

const summarizeButton = document.getElementById("summarizeButton");

const loader = document.getElementById("loader");

const resultCard = document.getElementById("resultCard");

const errorMessage = document.getElementById("errorMessage");

let selectedFile = null;


browseButton.addEventListener("click", () => {
    fileInput.click();
});


fileInput.addEventListener("change", (event) => {

    handleFile(event.target.files[0]);

});


/*function handleFile(file) {

    if (!file) return;

    const extension = file.name.split(".").pop().toLowerCase();

    if (!["pdf", "txt"].includes(extension)) {

        showError("Only PDF and TXT files are supported.");

        return;

    }

    if (file.size > 10 * 1024 * 1024) {

        showError("File size must be below 10 MB.");

        return;

    }

    selectedFile = file;

    document.getElementById("fileName").textContent =
        "📄 " + file.name;

    document.getElementById("fileDetails").classList.remove("hidden");

    errorMessage.classList.add("hidden");

}*/

function handleFile(file) {

    if (!file) return;

    const extension = file.name.split(".").pop().toLowerCase();

    if (!["pdf", "txt"].includes(extension)) {

        showError("Only PDF and TXT files are supported.");

        return;
    }

    // Maximum file size: 10 MB
    const maxSize = 10 * 1024 * 1024;

    if (file.size > maxSize) {

        showError(
            "File size exceeded! Maximum allowed file size is 10 MB."
        );

        selectedFile = null;

        fileInput.value = "";

        document.getElementById("fileDetails").classList.add("hidden");

        return;
    }

    selectedFile = file;

    document.getElementById("fileName").textContent =
        "📄 " + file.name + " (" + (file.size / (1024 * 1024)).toFixed(2) + " MB)";

    document.getElementById("fileDetails").classList.remove("hidden");

    errorMessage.classList.add("hidden");
}


document.getElementById("removeFile").addEventListener("click", () => {

    selectedFile = null;

    fileInput.value = "";

    document.getElementById("fileDetails").classList.add("hidden");

});


dropZone.addEventListener("dragover", (event) => {

    event.preventDefault();

    dropZone.classList.add("dragover");

});


dropZone.addEventListener("dragleave", () => {

    dropZone.classList.remove("dragover");

});


dropZone.addEventListener("drop", (event) => {

    event.preventDefault();

    dropZone.classList.remove("dragover");

    handleFile(event.dataTransfer.files[0]);

});


function showError(message) {

    errorMessage.textContent = message;

    errorMessage.classList.remove("hidden");

}


summarizeButton.addEventListener("click", async () => {

    if (!selectedFile) {

        showError("Please select a document first.");

        return;

    }

    const formData = new FormData();

    formData.append("file", selectedFile);

    formData.append(
        "mode",
        document.getElementById("summaryMode").value
    );

    loader.classList.remove("hidden");

    resultCard.classList.add("hidden");

    errorMessage.classList.add("hidden");

    summarizeButton.disabled = true;

    try {

        const response = await fetch("/api/summarize", {

            method: "POST",

            body: formData

        });

        const data = await response.json();

        if (!response.ok) {

            throw new Error(data.error || "Something went wrong.");

        }

        document.getElementById("summaryText").textContent =
            data.summary;

        document.getElementById("originalWords").textContent =
            data.original_words;

        document.getElementById("summaryWords").textContent =
            data.summary_words;

        document.getElementById("reduction").textContent =
            data.reduction + "%";

        resultCard.classList.remove("hidden");

        resultCard.scrollIntoView({
            behavior: "smooth"
        });

    }

    catch (error) {

        showError(error.message);

    }

    finally {

        loader.classList.add("hidden");

        summarizeButton.disabled = false;

    }

});


document.getElementById("copyButton").addEventListener("click", async () => {

    const summary = document.getElementById("summaryText").textContent;

    await navigator.clipboard.writeText(summary);

    alert("Summary copied successfully!");

});


document.getElementById("downloadButton").addEventListener("click", () => {

    const summary = document.getElementById("summaryText").textContent;

    const blob = new Blob([summary], {
        type: "text/plain"
    });

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;

    link.download = "AI-Document-Summary.txt";

    link.click();

    URL.revokeObjectURL(url);

});


document.getElementById("themeToggle").addEventListener("click", () => {

    document.body.classList.toggle("dark");

});