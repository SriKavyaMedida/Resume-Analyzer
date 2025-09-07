import spacy
from PyPDF2 import PdfReader

nlp = spacy.load("en_core_web_sm")

# You can move this list to a config file or database later
REQUIRED_SKILLS = [
    "python", "java", "sql", "machine learning", "deep learning",
    "flask", "django", "html", "css", "excel", "git", "javascript",
    "data analysis", "pandas", "numpy", "tensorflow", "pytorch"
]

def extract_text_from_pdf(file_path):
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text
    return text

def extract_skills(text):
    text = text.lower()
    return [skill for skill in REQUIRED_SKILLS if skill in text]

def extract_details(resume_text, job_description_text):
    doc = nlp(resume_text)
    email = next((token.text for token in doc if token.like_email), None)

    # Resume Skills
    resume_skills = extract_skills(resume_text)

    # ATS Score
    ats_score = round(len(resume_skills) / len(REQUIRED_SKILLS) * 100, 2)

    # Job Description Skills
    job_skills = extract_skills(job_description_text or "")

    # Match Score
    matched_skills = set(resume_skills).intersection(set(job_skills))
    match_score = round(len(matched_skills) / len(job_skills) * 100, 2) if job_skills else 0.0

    # Tips
    tips = []
    missing_skills = list(set(REQUIRED_SKILLS) - set(resume_skills))

    if missing_skills:
        tips.append(f"Add missing skills: {', '.join(sorted(missing_skills))}.")
    if not email or not email.endswith((".com", ".org", ".edu")):
        tips.append("Use a professional email address.")
    if ats_score < 60:
        tips.append("Consider improving your resume's technical content.")
    if match_score < 50 and job_skills:
        tips.append("Match your resume closer to the job description using similar terminology.")
    if len(resume_skills) < 3:
        tips.append("Include more technical or project-specific keywords.")

    return email, resume_skills, ats_score, match_score, tips
