import streamlit as st
import google.generativeai as genai
from PyPDF2 import PdfReader
from docx import Document
from io import StringIO
import os
import json
import sqlite3
import re
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("GOOGLE_API_KEY")

DB_FILE = "resume_screener.db"


def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS job_descriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            jd_text TEXT NOT NULL,
            upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL UNIQUE,
            resume_text TEXT NOT NULL,
            upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            jd_id INTEGER,
            resume_id INTEGER,
            filename TEXT,
            candidate_name TEXT,
            match_score INTEGER,
            summary TEXT,
            justification TEXT,
            skills TEXT,
            education TEXT,
            experience_years INTEGER,
            certifications TEXT,
            analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (jd_id) REFERENCES job_descriptions (id),
            FOREIGN KEY (resume_id) REFERENCES resumes (id)
        )
    ''')
    conn.commit()
    conn.close()


def add_jd_to_db(filename, jd_text):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO job_descriptions (filename, jd_text) VALUES (?, ?)",
        (filename, jd_text)
    )
    jd_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return jd_id


def add_resume_to_db(filename, resume_text):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR IGNORE INTO resumes (filename, resume_text) VALUES (?, ?)",
        (filename, resume_text)
    )
    resume_id = cursor.lastrowid
    if resume_id == 0:
        cursor.execute("SELECT id FROM resumes WHERE filename = ?", (filename,))
        resume_id = cursor.fetchone()[0]
    conn.commit()
    conn.close()
    return resume_id


def get_resume_text_from_db(filename):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT resume_text FROM resumes WHERE filename = ?", (filename,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None


def get_resume_id_by_filename(filename):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM resumes WHERE filename = ?", (filename,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None


def add_result_to_db(jd_id, resume_id, result):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO results (
            jd_id, resume_id, filename, candidate_name, match_score, 
            summary, justification, skills, education, experience_years, 
            certifications
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        jd_id,
        resume_id,
        result.get('filename'),
        result.get('candidate_name'),
        result.get('match_score'),
        result.get('summary'),
        result.get('justification'),
        json.dumps(result.get('skills', [])),
        json.dumps(result.get('education', [])),
        result.get('experience_years'),
        json.dumps(result.get('certifications', []))
    ))
    conn.commit()
    conn.close()


def get_all_jds():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, filename, upload_date FROM job_descriptions ORDER BY upload_date DESC"
    )
    jds = cursor.fetchall()
    conn.close()
    return jds


def get_all_resumes():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT id, filename FROM resumes ORDER BY filename ASC")
    resumes = cursor.fetchall()
    conn.close()
    return resumes


def get_resume_count():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(id) FROM resumes")
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_results_for_jd(jd_id):
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM results WHERE jd_id = ? ORDER BY match_score DESC", (jd_id,)
    )
    raw_results = cursor.fetchall()
    conn.close()

    results = []
    for row in raw_results:
        result_dict = dict(row)
        for key in ['skills', 'education', 'certifications']:
            if result_dict.get(key) and isinstance(result_dict[key], str):
                try:
                    result_dict[key] = json.loads(result_dict[key])
                except json.JSONDecodeError:
                    result_dict[key] = [result_dict[key]]
        results.append(result_dict)
    return results


def get_jd_text_by_id(jd_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT jd_text FROM job_descriptions WHERE id = ?", (jd_id,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None


def get_text_from_file(uploaded_file):
    text = ""
    try:
        name, extension = os.path.splitext(uploaded_file.name)
        if extension == '.txt':
            stringio = StringIO(uploaded_file.getvalue().decode("utf-8"))
            text = stringio.read()
        elif extension == '.pdf':
            pdf_reader = PdfReader(uploaded_file)
            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text
        elif extension == '.docx':
            doc = Document(uploaded_file)
            for para in doc.paragraphs:
                text += para.text + "\n"
    except Exception as e:
        st.error(f"Error reading file {uploaded_file.name}: {e}")
        return None
    return text


def extract_skills_from_jd(jd_text):
    if not API_KEY:
        st.error("API Key not configured.")
        return []
    try:
        genai.configure(api_key=API_KEY)
        model = genai.GenerativeModel('gemini-2.5-flash')
        prompt = f"""
        Analyze the following job description and extract a list of key skills (technical and soft).
        Return only a valid JSON object with a single key "skills" containing a list of strings.

        Job Description:
        {jd_text}

        Example output:
        {{ "skills": ["Python", "Machine Learning", "Data Analysis", "Project Management", "AWS"] }}
        """
        response = model.generate_content(prompt)
        cleaned_response = response.text.strip().replace("```json", "").replace("```", "").strip()
        result = json.loads(cleaned_response)
        return result.get("skills", [])
    except Exception as e:
        st.warning(f"Could not extract skills from JD using AI: {e}")
        return []


def extract_resume_features(text, skill_keywords):
    features = {
        "candidate_name": None,
        "skills": [],
        "education": [],
        "experience_years": None
    }
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    if lines:
        for line in lines:
            if len(line.split()) <= 5 and not re.search(r'@|www|gmail|linkedin', line, re.I):
                features["candidate_name"] = line.title()
                break

    if skill_keywords:
        found_skills = {
            word for word in skill_keywords
            if re.search(rf"\b{re.escape(word)}\b", text, re.I)
        }
        features["skills"] = sorted(list(found_skills))

    edu_keywords = ['btech', 'b.e', 'mtech', 'msc', 'bsc', 'mba', 'phd', 'bachelor', 'master']
    for line in lines:
        if any(kw in line.lower() for kw in edu_keywords):
            features["education"].append(line)

    exp_match = re.search(r'(\d+)\s*(?:\+)?\s*years?', text, re.I)
    if exp_match:
        features["experience_years"] = int(exp_match.group(1))

    return features


def get_gemini_analysis(job_description, resume):
    if not API_KEY:
        st.error("API Key not configured.")
        return None

    genai.configure(api_key=API_KEY)
    model = genai.GenerativeModel('gemini-2.5-flash')
    prompt_template = """
    You are an AI Resume Screener. Analyze the given job description and resume text carefully.

    ### Job Description
    {job_description}

    ### Resume
    {resume}

    ### Task
    1. Extract structured information from the resume:
       - candidate_name
       - total_experience (in years)
       - education (list of degrees with specialization and institutions)
       - skills (list of relevant technical and soft skills)
       - certifications (if any)

    2. Compare these extracted details with the job description and provide a match analysis.

    ### Output Format
    Return only a valid JSON object in the following structure:

    {{
      "candidate_name": "Full name from the resume",
      "skills": ["Python", "Machine Learning", "Data Analysis"],
      "education": ["B.Tech in Computer Science, XYZ University"],
      "experience_years": 3,
      "certifications": ["AWS Certified Cloud Practitioner"],
      "match_score": 8,
      "summary": "Candidate has strong data analysis and ML background aligned with JD.",
      "justification": "Resume matches most JD requirements including Python, ML, and data handling, but lacks deep NLP experience."
    }}

    ### Rules:
    - Always respond with valid JSON only.
    - The match_score must be an integer from 1–10.
    - Summaries and justifications must be factual based on resume content.
    - Ignore formatting artifacts (headers, footers, page numbers).
    """
    prompt = prompt_template.format(job_description=job_description, resume=resume)

    try:
        response = model.generate_content(prompt)
        cleaned_response = response.text.strip().replace("```json", "").replace("```", "").strip()
        return json.loads(cleaned_response)
    except Exception as e:
        st.error(f"An error occurred during Gemini API call: {e}")
        st.error(f"Raw API Response: {response.text if 'response' in locals() else 'No response'}")
        return None


init_db()
st.set_page_config(page_title="AI Resume Screening Assistant", layout="wide")
st.title("🤖 AI Resume Screening Assistant with Database")

if 'jd_id' not in st.session_state:
    st.session_state.jd_id = None
if 'jd_text' not in st.session_state:
    st.session_state.jd_text = None

with st.sidebar:
    st.header("1. Select or Upload Job Description")
    past_jds = get_all_jds()
    jd_options = {
        f"{jd[1]} ({datetime.strptime(jd[2].split('.')[0], '%Y-%m-%d %H:%M:%S').strftime('%b %d, %Y')})": jd[0]
        for jd in past_jds
    }
    if jd_options:
        selected_jd_display = st.selectbox(
            "Choose a past Job Description", options=list(jd_options.keys())
        )
        if st.button("Load Selected JD"):
            st.session_state.jd_id = jd_options[selected_jd_display]
            st.session_state.jd_text = get_jd_text_by_id(st.session_state.jd_id)
            st.success(f"Loaded '{selected_jd_display}'.")

    st.markdown("---")
    jd_file = st.file_uploader(
        "Or upload a new one (PDF, DOCX, TXT)", type=['pdf', 'docx', 'txt'], key="jd_uploader"
    )
    if jd_file:
        if st.button("Process New Job Description"):
            with st.spinner("Analyzing Job Description..."):
                jd_text = get_text_from_file(jd_file)
                if jd_text:
                    st.session_state.jd_text = jd_text
                    st.session_state.jd_id = add_jd_to_db(jd_file.name, jd_text)
                    st.success("New Job Description processed and saved!")
                    st.rerun()
                else:
                    st.error("Failed to read the job description file.")
    st.markdown("---")
    st.metric("Resumes in Database", get_resume_count())

st.header("2. Select and Upload Resumes for Analysis")
if st.session_state.jd_text:
    st.info(f"Currently analyzing against Job Description ID: **{st.session_state.jd_id}**")
    st.subheader("Select from existing resumes")
    all_resumes = get_all_resumes()
    resume_options = [r[1] for r in all_resumes]
    selected_db_resumes = st.multiselect(
        "Choose from resumes already in the database", options=resume_options
    )
    st.subheader("Or upload new resumes")
    new_resume_files = st.file_uploader(
        "Upload resumes (PDF, DOCX, TXT)", type=['pdf', 'docx', 'txt'], accept_multiple_files=True, key="resumes"
    )

    if st.button("Analyze Resumes"):
        if new_resume_files or selected_db_resumes:
            resumes_to_process = {}
            for resume_file in new_resume_files:
                resume_text = get_resume_text_from_db(resume_file.name)
                if not resume_text:
                    resume_text = get_text_from_file(resume_file)
                    if resume_text:
                        add_resume_to_db(resume_file.name, resume_text)
                if resume_text:
                    resumes_to_process[resume_file.name] = resume_text

            for filename in selected_db_resumes:
                if filename not in resumes_to_process:
                    resume_text = get_resume_text_from_db(filename)
                    if resume_text:
                        resumes_to_process[filename] = resume_text

            with st.spinner("Extracting skills from Job Description..."):
                jd_skills = extract_skills_from_jd(st.session_state.jd_text)
                if jd_skills:
                    st.success(f"Extracted {len(jd_skills)} skills from JD for local matching.")
                else:
                    st.warning("Could not extract skills from JD. Local matching may be less accurate.")

            with st.spinner(f"Analyzing {len(resumes_to_process)} resumes..."):
                progress_bar = st.progress(0)
                total_resumes = len(resumes_to_process)
                for i, (filename, resume_text) in enumerate(resumes_to_process.items()):
                    st.write(f"Analyzing: {filename}")
                    resume_id = get_resume_id_by_filename(filename)
                    if resume_id:
                        local_features = extract_resume_features(resume_text, jd_skills)
                        analysis = get_gemini_analysis(st.session_state.jd_text, resume_text)
                        if analysis:
                            analysis['filename'] = filename
                            
                            if not analysis.get('candidate_name') and local_features.get('candidate_name'):
                                analysis['candidate_name'] = local_features['candidate_name']
                            if not analysis.get('experience_years') and local_features.get('experience_years'):
                                analysis['experience_years'] = local_features['experience_years']
                            
                            gemini_skills = set(analysis.get('skills', []))
                            local_skills = set(local_features.get('skills', []))
                            analysis['skills'] = sorted(list(gemini_skills.union(local_skills)))
                            
                            add_result_to_db(st.session_state.jd_id, resume_id, analysis)
                    progress_bar.progress((i + 1) / total_resumes)
            st.success("Analysis complete!")
        else:
            st.warning("Please upload or select at least one resume.")
else:
    st.info("Please load or process a Job Description from the sidebar to begin.")

if st.session_state.jd_id:
    st.header("3. Analysis Results")
    results = get_results_for_jd(st.session_state.jd_id)
    if results:
        score_threshold = st.slider("Filter by minimum match score", 1, 10, 7)
        filtered_results = [res for res in results if res.get('match_score', 0) >= score_threshold]
        st.info(f"Displaying {len(filtered_results)} of {len(results)} saved candidates.")
        
        for result in filtered_results:
            st.markdown("---")
            col1, col2 = st.columns([1, 4])
            with col1:
                st.metric(label="Match Score", value=f"{result.get('match_score', 'N/A')}/10")
                st.metric(label="Experience", value=f"{result.get('experience_years', 'N/A')} yrs")
            with col2:
                st.subheader(result.get('candidate_name', 'Unknown'))
                st.caption(f"File: {result.get('filename', 'N/A')}")
                st.info(f"**Summary:** {result.get('summary', 'Not available.')}")
            
            with st.expander("**View Full Analysis**"):
                st.markdown(f"**Justification:** {result.get('justification', 'No justification provided.')}")
                
                st.markdown("**Skills:**")
                skills = result.get('skills', [])
                if skills:
                    st.write(' | '.join(f'`{s}`' for s in skills))
                else:
                    st.write("No specific skills extracted.")

                st.markdown("**Education:**")
                education = result.get('education', [])
                if education:
                    for edu in education:
                        st.write(f"- {edu}")
                else:
                    st.write("No education details extracted.")

                st.markdown("**Certifications:**")
                certs = result.get('certifications', [])
                if certs:
                    for cert in certs:
                        st.write(f"- {cert}")
                else:
                    st.write("No certifications found.")
    else:
        st.info("No resumes have been analyzed for this job description yet.")