
# 🧠 Smart Resume Screener 
### _An AI-Powered Resume Screening Assistant_

---

## 📘 Project Overview
Smart Resume Screener is an intelligent web-based tool that automatically parses resumes, extracts structured information (skills, education, experience), and compares them against job descriptions using **Google Gemini LLM**.  
It computes a **match score (1–10)** for each candidate and provides a **summary, justification**, and **ranked results** with database persistence.

---

## 🎯 Objective
To automate the recruitment screening process by:
- Parsing multiple resumes in various formats (PDF, DOCX, TXT)
- Extracting candidate information (skills, experience, education)
- Comparing resumes against a given Job Description (JD)
- Generating a semantic match score and textual justification
- Displaying shortlisted candidates in a user-friendly dashboard

---

## 🧩 Key Features
✅ **AI-Driven Matching** – Uses Gemini 2.5 LLM to evaluate resume–JD fit  
✅ **Multi-format Input** – Supports PDF, DOCX, and TXT resumes  
✅ **Skill Extraction** – Automatically detects technical & soft skills from JD  
✅ **Database Integration** – Stores JDs, resumes, and analysis results using SQLite  
✅ **Interactive Dashboard** – Built with Streamlit for seamless user interaction  
✅ **Structured Output** – Results include candidate name, education, skills, certifications, and match justification  

---

## 🏗️ Architecture
```
+----------------------------+
|       User Interface       |
|  (Streamlit Web App)       |
+-------------+--------------+
              |
              v
+----------------------------+
|   Resume & JD Processing   |
|  - PyPDF2 for PDF parsing  |
|  - python-docx for DOCX    |
|  - Text cleaning & regex   |
+-------------+--------------+
              |
              v
+----------------------------+
|     Google Gemini LLM      |
|  - Skill extraction from JD |
|  - Resume–JD comparison     |
|  - JSON structured output   |
+-------------+--------------+
              |
              v
+----------------------------+
|      SQLite Database       |
| job_descriptions / resumes |
|       / results tables     |
+----------------------------+
```

---

## ⚙️ Tech Stack
| Component | Technology Used |
|------------|----------------|
| Frontend | Streamlit |
| Backend | Python |
| AI Model | Google Gemini 2.5 Flash |
| Database | SQLite3 |
| Libraries | `PyPDF2`, `python-docx`, `dotenv`, `google-generativeai`, `json`, `re`, `datetime` |
| Environment | `.env` for API key management |

---

## 🧠 Core Functionalities

### 🗂️ Database Schema
| Table | Purpose |
|--------|----------|
| `job_descriptions` | Stores uploaded job descriptions |
| `resumes` | Stores uploaded resumes and extracted text |
| `results` | Stores AI screening results (match score, justification, etc.) |

### 🔍 Resume & JD Analysis Workflow
1. Upload a **Job Description** (PDF/DOCX/TXT)  
2. Upload one or more **Resumes**  
3. System:
   - Extracts text using PyPDF2 / python-docx  
   - Extracts key skills from JD via LLM  
   - Extracts structured resume data via regex and keywords  
   - Sends data to Gemini model for deep semantic analysis  
4. Displays:
   - Match Score (1–10)  
   - Candidate Name  
   - Experience (Years)  
   - Skills, Education, Certifications  
   - Summary & Justification  

---

## 🧾 Example LLM Prompt
```
You are an AI Resume Screener. Analyze the given job description and resume.

Return only valid JSON:
{
  "candidate_name": "Full name",
  "skills": ["Python", "Machine Learning"],
  "education": ["B.Tech in CSE, XYZ University"],
  "experience_years": 3,
  "certifications": ["AWS Certified"],
  "match_score": 8,
  "summary": "Strong ML background aligned with JD.",
  "justification": "Matches Python and data handling but lacks NLP experience."
}
```

---

## 💾 Setup & Installation

### 1️⃣ Clone the Repository
```bash
git clone https://github.com/viveksingh2109/smart-resume-screener.git
cd smart-resume-screener
```

### 2️⃣ Install Dependencies
```bash
pip install -r requirements.txt
```

Example `requirements.txt`:
```
streamlit
PyPDF2
python-docx
google-generativeai
python-dotenv
sqlite3
```

### 3️⃣ Configure Environment
Create a `.env` file in the project root:
```
GOOGLE_API_KEY=your_gemini_api_key_here
```

### 4️⃣ Run the Application
```bash
streamlit run main.py
```

---

## 🧮 Sample Output
**Streamlit Dashboard:**
- Displays uploaded JD and resume count  
- Shows progress bar while analyzing  
- Filters candidates by minimum match score  
- Expands sections for skills, education, certifications, and justifications  

---

## 🧑‍💻 Directory Structure
```
smart-resume-screener/
│
├── main.py                # Main Streamlit App
├── requirements.txt           # Dependencies
├── .env                       # API key file
├── resume_screener.db         # SQLite database (auto-created)
└── README.md                  # Documentation
```

---

## 📊 Evaluation Criteria Coverage
| Criterion | Implementation | Achieved |
|------------|----------------|-----------|
| Resume Parsing | ✅ PDF/DOCX/TXT supported | ✔ |
| Skill Extraction | ✅ LLM-based + Regex fallback | ✔ |
| Match Scoring | ✅ LLM JSON output with reasoning | ✔ |
| Database Integration | ✅ SQLite3 persistent storage | ✔ |
| Dashboard | ✅ Streamlit web interface | ✔ |

---

## 🏁 Future Improvements
- Support for **multi-language resumes**  
- Integration with **HR Applicant Tracking Systems (ATS)**  
- Advanced **visual analytics** (charts, candidate ranking)  
- **Email-based resume submissions**

---


## 🪄 License
This project is open-source and licensed under the **MIT License**.
