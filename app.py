import os
import io
from flask import Flask, render_template, request, send_file
from werkzeug.utils import secure_filename
from resume_parser import extract_text_from_pdf, extract_details
from db_config import get_db_connection
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'

if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

# In-memory storage for result
last_result = {}

@app.route('/', methods=['GET', 'POST'])
def index():
    global last_result
    if request.method == 'POST':
        file = request.files.get('resume')
        job_description = request.form.get('job_description')

        if file and file.filename.endswith('.pdf'):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)

            # Extract and analyze
            text = extract_text_from_pdf(filepath)
            email, skills, ats_score, match_score, tips = extract_details(text, job_description)

            # Store in MySQL
            try:
                db = get_db_connection()
                cursor = db.cursor()
                cursor.execute(
                    "INSERT INTO resumes (name, email, skills, score) VALUES (%s, %s, %s, %s)",
                    (filename, email or "Not Found", ', '.join(skills), ats_score)
                )
                db.commit()
                cursor.close()
                db.close()
            except Exception as e:
                print("❌ Database Error:", e)

            # Store result for download and view
            last_result = {
                'email': email,
                'skills': skills,
                'ats_score': ats_score,
                'match_score': match_score,
                'tips': tips
            }

            return render_template('result.html', result=last_result)

    return render_template('index.html')


@app.route('/download-report')
def download_report():
    global last_result
    if not last_result:
        return "No analysis data available.", 400

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    p.setFont("Helvetica", 12)

    y = 750
    p.drawString(100, y, "Resume Analysis Report")
    y -= 30
    p.drawString(100, y, f"Email: {last_result.get('email', 'Not Found')}")
    y -= 30
    p.drawString(100, y, f"ATS Score: {last_result.get('ats_score')}%")
    y -= 30
    p.drawString(100, y, f"Job Match Score: {last_result.get('match_score')}%")
    y -= 30
    p.drawString(100, y, f"Skills: {', '.join(last_result.get('skills', []))}")
    y -= 40
    p.drawString(100, y, "Tips to Improve:")
    for tip in last_result.get('tips', []):
        y -= 20
        p.drawString(120, y, f"- {tip}")

    p.showPage()
    p.save()

    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="Resume_Report.pdf", mimetype='application/pdf')


if __name__ == '__main__':
    app.run(debug=True)
