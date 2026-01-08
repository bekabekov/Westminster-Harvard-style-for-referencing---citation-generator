"""
Westminster Harvard Citation Generator - Web Interface
A beautiful Flask web app for generating citations from PDFs

Run: python3 web_app.py
Open: http://localhost:5000
"""

from flask import Flask, render_template_string, request, jsonify
import tempfile
import os
from citation_engine import CitationEngine

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Westminster Harvard Citation Generator</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
            min-height: 100vh;
            color: #fff;
        }
        
        .container {
            max-width: 900px;
            margin: 0 auto;
            padding: 40px 20px;
        }
        
        header {
            text-align: center;
            margin-bottom: 40px;
        }
        
        h1 {
            font-size: 2.5rem;
            margin-bottom: 10px;
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        
        .subtitle {
            color: #8892b0;
            font-size: 1.1rem;
        }
        
        .upload-section {
            background: rgba(255, 255, 255, 0.05);
            border-radius: 20px;
            padding: 40px;
            margin-bottom: 30px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
        }
        
        .drop-zone {
            border: 2px dashed rgba(0, 212, 255, 0.5);
            border-radius: 15px;
            padding: 60px 20px;
            text-align: center;
            cursor: pointer;
            transition: all 0.3s ease;
        }
        
        .drop-zone:hover, .drop-zone.dragover {
            border-color: #00d4ff;
            background: rgba(0, 212, 255, 0.1);
        }
        
        .drop-zone-icon {
            font-size: 4rem;
            margin-bottom: 15px;
        }
        
        .drop-zone-text {
            font-size: 1.2rem;
            color: #ccd6f6;
        }
        
        .drop-zone-hint {
            font-size: 0.9rem;
            color: #8892b0;
            margin-top: 10px;
        }
        
        #fileInput {
            display: none;
        }
        
        .options-row {
            display: flex;
            gap: 20px;
            margin-top: 25px;
            flex-wrap: wrap;
        }
        
        .option-group {
            flex: 1;
            min-width: 200px;
        }
        
        .option-group label {
            display: block;
            margin-bottom: 8px;
            color: #8892b0;
            font-size: 0.9rem;
        }
        
        .option-group input {
            width: 100%;
            padding: 12px 15px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 10px;
            background: rgba(0, 0, 0, 0.3);
            color: #fff;
            font-size: 1rem;
        }
        
        .option-group input:focus {
            outline: none;
            border-color: #00d4ff;
        }
        
        .btn {
            display: inline-block;
            padding: 15px 40px;
            border: none;
            border-radius: 10px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            margin-top: 20px;
        }
        
        .btn-primary {
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            color: #fff;
        }
        
        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 30px rgba(0, 212, 255, 0.3);
        }
        
        .btn-primary:disabled {
            opacity: 0.5;
            cursor: not-allowed;
            transform: none;
        }
        
        .results-section {
            display: none;
        }
        
        .results-section.active {
            display: block;
        }
        
        .result-card {
            background: rgba(255, 255, 255, 0.05);
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 20px;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        
        .result-card h3 {
            color: #00d4ff;
            margin-bottom: 15px;
            font-size: 1.1rem;
        }
        
        .citation-box {
            background: rgba(0, 0, 0, 0.4);
            border-radius: 10px;
            padding: 15px 20px;
            margin: 10px 0;
            font-family: 'Courier New', monospace;
            position: relative;
        }
        
        .citation-box code {
            color: #64ffda;
            word-break: break-word;
        }
        
        .copy-btn {
            position: absolute;
            top: 10px;
            right: 10px;
            background: rgba(0, 212, 255, 0.2);
            border: none;
            padding: 5px 10px;
            border-radius: 5px;
            color: #00d4ff;
            cursor: pointer;
            font-size: 0.8rem;
        }
        
        .copy-btn:hover {
            background: rgba(0, 212, 255, 0.4);
        }
        
        .metadata-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
            gap: 15px;
        }
        
        .metadata-item {
            background: rgba(0, 0, 0, 0.2);
            padding: 10px 15px;
            border-radius: 8px;
        }
        
        .metadata-item .label {
            font-size: 0.8rem;
            color: #8892b0;
        }
        
        .metadata-item .value {
            color: #ccd6f6;
            margin-top: 3px;
        }
        
        .loading {
            text-align: center;
            padding: 40px;
        }
        
        .spinner {
            width: 50px;
            height: 50px;
            border: 3px solid rgba(0, 212, 255, 0.2);
            border-top-color: #00d4ff;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin: 0 auto 20px;
        }
        
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        
        .error {
            background: rgba(255, 82, 82, 0.2);
            border: 1px solid rgba(255, 82, 82, 0.5);
            padding: 15px 20px;
            border-radius: 10px;
            color: #ff5252;
        }
        
        footer {
            text-align: center;
            margin-top: 50px;
            color: #8892b0;
            font-size: 0.9rem;
        }
        
        @media (max-width: 600px) {
            h1 { font-size: 1.8rem; }
            .upload-section { padding: 25px; }
            .drop-zone { padding: 40px 15px; }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>📚 Westminster Harvard Citation Generator</h1>
            <p class="subtitle">Upload a PDF and get instant citations in Westminster Harvard format</p>
        </header>
        
        <div class="upload-section">
            <div class="drop-zone" id="dropZone">
                <div class="drop-zone-icon">📄</div>
                <div class="drop-zone-text">Drop your PDF here or click to browse</div>
                <div class="drop-zone-hint">Supports academic papers, books, reports, and more</div>
            </div>
            <input type="file" id="fileInput" accept=".pdf">
            
            <div class="options-row">
                <div class="option-group">
                    <label for="pageNumber">Page Number (for direct quotes)</label>
                    <input type="number" id="pageNumber" placeholder="e.g., 42">
                </div>
                <div class="option-group">
                    <label for="accessDate">Access Date (optional)</label>
                    <input type="date" id="accessDate">
                </div>
            </div>
            
            <button class="btn btn-primary" id="generateBtn" disabled>Generate Citations</button>
        </div>
        
        <div class="loading" id="loadingSection" style="display: none;">
            <div class="spinner"></div>
            <p>Analyzing your document...</p>
        </div>
        
        <div class="results-section" id="resultsSection">
            <div class="result-card">
                <h3>📊 Detected Information</h3>
                <div class="metadata-grid" id="metadataGrid"></div>
            </div>
            
            <div class="result-card">
                <h3>📌 In-Text Citations</h3>
                <div id="inTextCitations"></div>
            </div>
            
            <div class="result-card">
                <h3>📚 Full Reference (for Bibliography)</h3>
                <div class="citation-box">
                    <code id="fullReference"></code>
                    <button class="copy-btn" onclick="copyToClipboard('fullReference')">Copy</button>
                </div>
            </div>
        </div>
    </div>
    
    <footer>
        <p>Westminster Harvard Citation Generator • Built with ❤️ by Claude</p>
    </footer>
    
    <script>
        const dropZone = document.getElementById('dropZone');
        const fileInput = document.getElementById('fileInput');
        const generateBtn = document.getElementById('generateBtn');
        const loadingSection = document.getElementById('loadingSection');
        const resultsSection = document.getElementById('resultsSection');
        
        let selectedFile = null;
        
        // Drag and drop handlers
        dropZone.addEventListener('click', () => fileInput.click());
        
        dropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropZone.classList.add('dragover');
        });
        
        dropZone.addEventListener('dragleave', () => {
            dropZone.classList.remove('dragover');
        });
        
        dropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropZone.classList.remove('dragover');
            const files = e.dataTransfer.files;
            if (files.length && files[0].type === 'application/pdf') {
                handleFile(files[0]);
            }
        });
        
        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length) {
                handleFile(e.target.files[0]);
            }
        });
        
        function handleFile(file) {
            selectedFile = file;
            dropZone.querySelector('.drop-zone-text').textContent = file.name;
            dropZone.querySelector('.drop-zone-icon').textContent = '✅';
            generateBtn.disabled = false;
        }
        
        generateBtn.addEventListener('click', async () => {
            if (!selectedFile) return;
            
            // Show loading
            loadingSection.style.display = 'block';
            resultsSection.classList.remove('active');
            generateBtn.disabled = true;
            
            try {
                const formData = new FormData();
                formData.append('file', selectedFile);
                formData.append('page_number', document.getElementById('pageNumber').value || '');
                formData.append('access_date', document.getElementById('accessDate').value || '');
                
                const response = await fetch('/generate', {
                    method: 'POST',
                    body: formData
                });
                
                const result = await response.json();
                
                if (result.error) {
                    throw new Error(result.error);
                }
                
                displayResults(result);
            } catch (error) {
                alert('Error: ' + error.message);
            } finally {
                loadingSection.style.display = 'none';
                generateBtn.disabled = false;
            }
        });
        
        function displayResults(result) {
            // Display metadata
            const metadataGrid = document.getElementById('metadataGrid');
            const metadata = result.metadata;
            metadataGrid.innerHTML = `
                <div class="metadata-item">
                    <div class="label">Type</div>
                    <div class="value">${metadata.source_type || 'Unknown'}</div>
                </div>
                <div class="metadata-item">
                    <div class="label">Authors</div>
                    <div class="value">${metadata.authors?.join(', ') || 'Not detected'}</div>
                </div>
                <div class="metadata-item">
                    <div class="label">Year</div>
                    <div class="value">${metadata.year || 'Not detected'}</div>
                </div>
                <div class="metadata-item">
                    <div class="label">Title</div>
                    <div class="value">${metadata.title || 'Not detected'}</div>
                </div>
                <div class="metadata-item">
                    <div class="label">Publisher</div>
                    <div class="value">${metadata.publisher || 'Not detected'}</div>
                </div>
                <div class="metadata-item">
                    <div class="label">Pages</div>
                    <div class="value">${metadata.total_pages}</div>
                </div>
            `;
            
            // Display in-text citations
            const inTextDiv = document.getElementById('inTextCitations');
            const citations = result.in_text_citations;
            let citationsHtml = `
                <div class="citation-box">
                    <code>${citations.standard}</code>
                    <button class="copy-btn" onclick="copyText('${citations.standard}')">Copy</button>
                </div>
                <div class="citation-box">
                    <code>${citations.author_in_sentence}</code>
                    <button class="copy-btn" onclick="copyText('${citations.author_in_sentence}')">Copy</button>
                </div>
            `;
            
            if (citations.direct_quote) {
                citationsHtml += `
                    <div class="citation-box">
                        <code>${citations.direct_quote}</code>
                        <button class="copy-btn" onclick="copyText('${citations.direct_quote}')">Copy</button>
                    </div>
                `;
            }
            
            inTextDiv.innerHTML = citationsHtml;
            
            // Display full reference
            document.getElementById('fullReference').textContent = result.full_reference;
            
            // Show results
            resultsSection.classList.add('active');
        }
        
        function copyToClipboard(elementId) {
            const text = document.getElementById(elementId).textContent;
            navigator.clipboard.writeText(text);
            event.target.textContent = 'Copied!';
            setTimeout(() => event.target.textContent = 'Copy', 2000);
        }
        
        function copyText(text) {
            navigator.clipboard.writeText(text);
            event.target.textContent = 'Copied!';
            setTimeout(() => event.target.textContent = 'Copy', 2000);
        }
    </script>
</body>
</html>
'''


@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route('/generate', methods=['POST'])
def generate():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not file.filename.lower().endswith('.pdf'):
            return jsonify({'error': 'Only PDF files are supported'}), 400
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
            file.save(tmp.name)
            tmp_path = tmp.name
        
        try:
            # Process with citation engine
            engine = CitationEngine()
            engine.extract_from_pdf(tmp_path)
            
            # Get optional page number
            page_number = request.form.get('page_number')
            if page_number:
                try:
                    page_number = int(page_number)
                except ValueError:
                    page_number = None
            
            # Generate citations
            result = engine.generate_all(page_number=page_number)
            
            return jsonify(result)
            
        finally:
            # Clean up temp file
            os.unlink(tmp_path)
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/health')
def health():
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    print("=" * 60)
    print("Westminster Harvard Citation Generator")
    print("=" * 60)
    print("\nStarting web server...")
    print("Open http://localhost:5000 in your browser")
    print("\nPress Ctrl+C to stop")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=True)
