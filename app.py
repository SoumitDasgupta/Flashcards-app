import os
from flask import Flask, request, render_template_string
import requests
import PyPDF2

app = Flask(__name__)

# Simple HTML UI
UPLOAD_FORM = """
<!DOCTYPE html>
<html>
<head>
    <title>Flashcard Generator</title>
</head>
<body style="font-family: Arial; margin: 40px;">
    <h1>📚 Flashcard Generator</h1>
    <form method="post" enctype="multipart/form-data">
        <input type="file" name="file" required>
        <button type="submit">Generate Flashcards</button>
    </form>
    <hr>
    {% if flashcards %}
        <h2>Generated Flashcards:</h2>
        <ul>
        {% for q, a in flashcards %}
            <li><b>Q:</b> {{ q }} <br> <b>A:</b> {{ a }}</li><br>
        {% endfor %}
        </ul>
    {% endif %}
</body>
</html>
"""

# Function to call Ollama API
def ask_ollama(text):
    url = "http://127.0.0.1:11434/api/generate"
    prompt = f"Create 10 clear, useful student flashcards from the following text. Format as Q: question A: answer.\n\n{text}"
    
    response = requests.post(url, json={
        "model": "mistral",
        "prompt": prompt
    }, stream=True)

    output = ""
    for line in response.iter_lines():
        if line:
            data = line.decode("utf-8")
            if '"response":"' in data:
                part = data.split('"response":"')[1].split('"')[0]
                output += part
    return output

# Extract text from PDF
def extract_text_from_pdf(file_stream):
    reader = PyPDF2.PdfReader(file_stream)
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"
    return text

# Route for upload + flashcard generation
@app.route("/", methods=["GET", "POST"])
def index():
    flashcards = []
    if request.method == "POST":
        file = request.files["file"]
        if file:
            filename = file.filename.lower()
            if filename.endswith(".pdf"):
                text = extract_text_from_pdf(file)
            else:
                text = file.read().decode("utf-8", errors="ignore")

            result = ask_ollama(text)

            # Parse output into Q/A pairs
            q = ""
            for line in result.split("\n"):
                if line.strip().startswith("Q:"):
                    q = line.strip()[2:].strip()
                elif line.strip().startswith("A:") and q:
                    a = line.strip()[2:].strip()
                    flashcards.append((q, a))
                    q = ""

    return render_template_string(UPLOAD_FORM, flashcards=flashcards)


if __name__ == "__main__":
    app.run(debug=True)
