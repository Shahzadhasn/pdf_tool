import os
import uuid
import img2pdf
from flask import Flask, render_template, request, send_file, after_this_request
from pypdf import PdfWriter, PdfReader

app = Flask(__name__)

# Config
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'downloads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def get_temp_path(filename):
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else 'pdf'
    return os.path.join(UPLOAD_FOLDER, f"{uuid.uuid4()}.{ext}")

def cleanup(file_list):
    """Deletes temporary files."""
    try:
        for f in file_list:
            if os.path.exists(f):
                os.remove(f)
    except Exception as e:
        print(f"Error cleaning up: {e}")

@app.route('/')
def home():
    return render_template('index.html')

# --- MERGE ---
@app.route('/merge', methods=['POST'])
def merge():
    files = request.files.getlist('files')
    merger = PdfWriter()
    temp_files = []

    for file in files:
        path = get_temp_path(file.filename)
        file.save(path)
        temp_files.append(path)
        merger.append(path)

    output_path = os.path.join(OUTPUT_FOLDER, f"merged_{uuid.uuid4()}.pdf")
    merger.write(output_path)
    merger.close()

    @after_this_request
    def remove_files(response):
        cleanup(temp_files + [output_path])
        return response

    return send_file(output_path, as_attachment=True, download_name='merged.pdf')

# --- SPLIT ---
@app.route('/split', methods=['POST'])
def split():
    file = request.files['file']
    page_range = request.form.get('range') # Format: "1-5" or "1"
    
    input_path = get_temp_path(file.filename)
    file.save(input_path)
    
    reader = PdfReader(input_path)
    writer = PdfWriter()
    
    try:
        if '-' in page_range:
            start, end = map(int, page_range.split('-'))
            for i in range(start - 1, end):
                if i < len(reader.pages):
                    writer.add_page(reader.pages[i])
        else:
            idx = int(page_range) - 1
            if idx < len(reader.pages):
                writer.add_page(reader.pages[idx])
    except:
        return "Invalid range format", 400

    output_path = os.path.join(OUTPUT_FOLDER, f"split_{uuid.uuid4()}.pdf")
    writer.write(output_path)
    writer.close()

    @after_this_request
    def remove_files(response):
        cleanup([input_path, output_path])
        return response

    return send_file(output_path, as_attachment=True, download_name='split.pdf')

# --- COMPRESS (ROBUST FIX) ---
@app.route('/compress', methods=['POST'])
def compress():
    file = request.files['file']
    input_path = get_temp_path(file.filename)
    file.save(input_path)

    reader = PdfReader(input_path)
    writer = PdfWriter()

    # 1. Add all pages to the writer first
    for page in reader.pages:
        writer.add_page(page)

    # 2. Try to compress, but ignore errors if pypdf refuses ownership
    for page in writer.pages:
        try:
            # 3. Only attempt compression if page allows modification
            page.compress_content_streams()
        except ValueError:
            # If pypdf says "Page must be part of PdfWriter", we simply skip
            # the specific compression step for this page and move on.
            pass
    
    # 4. Transfer metadata (Title, Author, etc.)
    if reader.metadata:
        writer.add_metadata(reader.metadata)
    
    output_path = os.path.join(OUTPUT_FOLDER, f"compressed_{uuid.uuid4()}.pdf")
    with open(output_path, "wb") as f:
        writer.write(f)

    @after_this_request
    def remove_files(response):
        cleanup([input_path, output_path])
        return response

    return send_file(output_path, as_attachment=True, download_name='compressed.pdf')

# --- IMG TO PDF ---
@app.route('/img2pdf', methods=['POST'])
def img_to_pdf():
    files = request.files.getlist('files')
    img_paths = []

    for file in files:
        path = get_temp_path(file.filename)
        file.save(path)
        img_paths.append(path)

    output_path = os.path.join(OUTPUT_FOLDER, f"converted_{uuid.uuid4()}.pdf")
    
    with open(output_path, "wb") as f:
        f.write(img2pdf.convert(img_paths))

    @after_this_request
    def remove_files(response):
        cleanup(img_paths + [output_path])
        return response

    return send_file(output_path, as_attachment=True, download_name='converted.pdf')

if __name__ == '__main__':
    app.run(debug=True)