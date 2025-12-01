// Tab Logic
function switchTab(tabId) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
    
    document.getElementById(tabId).classList.add('active');
    // Highlight button (simple logic based on order or text)
    const buttons = document.querySelectorAll('.tab-btn');
    if(tabId === 'merge') buttons[0].classList.add('active');
    if(tabId === 'split') buttons[1].classList.add('active');
    if(tabId === 'compress') buttons[2].classList.add('active');
    if(tabId === 'convert') buttons[3].classList.add('active');
}

// Visual feedback for file selection
document.querySelectorAll('input[type="file"]').forEach(input => {
    input.addEventListener('change', function() {
        const label = this.parentElement;
        if(this.files.length > 0) {
            label.style.background = "#fff";
            label.style.color = "#000";
            label.childNodes[0].nodeValue = `${this.files.length} FILE(S) SELECTED`;
        }
    });
});

// Generic Processor
async function handleForm(event, url) {
    event.preventDefault();
    const btn = event.target.querySelector('button');
    const status = document.getElementById('status-bar');
    const formData = new FormData(event.target);

    btn.disabled = true;
    btn.innerText = "PROCESSING...";
    status.innerText = "UPLOADING AND PROCESSING...";

    try {
        const res = await fetch(url, { method: 'POST', body: formData });
        
        if(!res.ok) throw new Error("Server Error");

        const blob = await res.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        
        // Extract filename or default
        let filename = "document.pdf";
        const disposition = res.headers.get('Content-Disposition');
        if (disposition && disposition.indexOf('attachment') !== -1) {
            const filenameRegex = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/;
            const matches = filenameRegex.exec(disposition);
            if (matches != null && matches[1]) { 
                filename = matches[1].replace(/['"]/g, '');
            }
        }

        a.href = downloadUrl;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();

        status.innerText = "SUCCESS. DOWNLOAD STARTED.";
        
        // Reset Form Visuals
        event.target.reset();
        const label = event.target.querySelector('.file-label');
        label.style.background = "transparent";
        label.style.color = "#fff";
        label.childNodes[0].nodeValue = label.getAttribute('data-original') || "CHOOSE FILES";

    } catch (e) {
        status.innerText = "ERROR: " + e.message;
    } finally {
        btn.disabled = false;
        btn.innerText = "PROCESS";
    }
}

// Bind Events
document.getElementById('mergeForm').addEventListener('submit', (e) => handleForm(e, '/merge'));
document.getElementById('splitForm').addEventListener('submit', (e) => handleForm(e, '/split'));
document.getElementById('compressForm').addEventListener('submit', (e) => handleForm(e, '/compress'));
document.getElementById('convertForm').addEventListener('submit', (e) => handleForm(e, '/img2pdf'));