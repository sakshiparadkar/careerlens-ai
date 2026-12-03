# CareerLens – AI-Powered Resume & Job Matching System

**Understand Your Fit. Identify Your Gaps. Build Your Career.**

CareerLens is an AI-powered resume analysis and job matching application that helps candidates understand how well their resumes align with job descriptions. It uses a **Retrieval-Augmented Generation (RAG) approach with hybrid retrieval**, combining semantic search and keyword-based retrieval to identify relevant skills, evaluate job fit, and provide actionable insights.

<p align="center">
  <a href="https://careerlens-ai-bysakshi.streamlit.app/">
    <strong>🚀 Live Demo – Try CareerLens</strong>
  </a>
</p>

---

## 📸 Application Screenshots

### 1. Homepage
![CareerLens Homepage](./screenshots/01-homepage.png)

### 2. Resume Analysis
![Resume Analysis](./screenshots/02-resume-analysis.png)

### 3. Job Comparison
![Job Comparison](./screenshots/03-job-comparison.png)

### 4. ATS Keyword Check
![ATS Keyword Check](./screenshots/04-ats-keyword-check.png)

### 5. Resume Rewriter
![Resume Rewriter](./screenshots/05-resume-rewriter.png)

### 6. Analysis Report
![Analysis Report](./screenshots/06-analysis-report.png)

---

## ✨ Key Features

### 1. Resume & Job Fit Analysis
- Upload resumes in PDF or TXT format.
- Analyze resume alignment with job descriptions.
- Calculate job-fit scores.
- Identify matched, weak, and missing skills.
- Highlight strengths and improvement areas.
- Generate personalized learning recommendations.

### 2. Job Comparison
- Compare multiple job descriptions against one resume.
- Evaluate job-fit scores across opportunities.
- Identify the strongest job matches.
- Understand skill requirements across different roles.

### 3. ATS Keyword Analysis
- Identify relevant keywords from job descriptions.
- Check keyword coverage in the resume.
- Highlight missing keywords.
- Improve resume alignment with job requirements.

### 4. Resume Rewriter & Interview Preparation
- Generate improved resume bullet points.
- Use available resume evidence to guide suggestions.
- Generate relevant interview preparation questions.

### 5. Personalized Learning Plan
- Identify skill gaps based on job requirements.
- Highlight areas that need improvement.
- Provide learning recommendations to help candidates prepare for target roles.

### 6. Job Market Insights
- Analyze skill demand across multiple job descriptions.
- Identify frequently requested skills.
- Compare job-market skill requirements with resume skills.

### 7. Downloadable Analysis Report
- Generate a PDF report of resume analysis.
- Access job-fit results and skill-gap insights.
- Download analysis results for future reference.

---

## 🧠 How CareerLens Works

CareerLens follows a document-processing and hybrid retrieval workflow:

1. **Resume Upload:** The user uploads a PDF or TXT resume.
2. **Text Extraction:** Resume content is extracted for analysis.
3. **Text Chunking:** Extracted content is divided into smaller chunks for retrieval.
4. **Hybrid Retrieval:** FAISS semantic retrieval and BM25 keyword retrieval identify relevant information.
5. **Job Description Analysis:** Retrieved resume information is compared against job requirements.
6. **Skill Evaluation:** Skills are categorized into matched, weak, and missing areas.
7. **Results Generation:** CareerLens presents job-fit insights, keyword analysis, recommendations, and reports.

### RAG & Hybrid Retrieval

CareerLens uses a hybrid retrieval approach to improve the relevance of resume and job-description matching.

| Technology | Purpose |
|---|---|
| RAG | Retrieves relevant resume information to support analysis |
| FAISS | Performs semantic similarity-based retrieval |
| BM25 | Performs keyword-based information retrieval |
| Hybrid Retrieval | Combines semantic and keyword-based retrieval |
| Text Chunking | Divides documents into smaller retrievable sections |

**Chunking Configuration:**
- Chunk Size: 600
- Chunk Overlap: 80

---

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Frontend & Application | Streamlit, HTML, CSS |
| Data Processing | Pandas |
| Retrieval & Search | RAG, FAISS, BM25 |
| Visualization | Plotly |
| PDF Report Generation | ReportLab |
| Caching / Fingerprinting | Hashlib |
| Development Tools | VS Code, Git, GitHub |

---

## 📂 Project Structure

```text
CareerLens/
│
├── app.py
├── requirements.txt
├── README.md
│
├── src/
│   ├── analyzer.py
│   ├── ats.py
│   ├── chunker.py
│   ├── compare.py
│   ├── errors.py
│   ├── loader.py
│   ├── report.py
│   ├── retriever.py
│   ├── scoring.py
│   └── skills.py
│
├── ui/
│   ├── charts.py
│   ├── components.py
│   └── styles.py
│
├── eval/
│   └── sample_resume.txt
│
└── screenshots/
    ├── 01-homepage.png
    ├── 02-resume-analysis.png
    ├── 03-job-comparison.png
    ├── 04-ats-keyword-check.png
    ├── 05-resume-rewriter.png
    └── 06-analysis-report.png
```

---

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/sakshiparadkar/careerlens-ai.git
```

### 2. Navigate to the Project Directory

```bash
cd careerlens-ai
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

**Windows:**
```bash
venv\Scripts\activate
```

**Mac/Linux:**
```bash
source venv/bin/activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the Application

```bash
python -m streamlit run app.py
```

The application will open in your browser.

---

## 🎯 Project Objective

The objective of CareerLens is to make resume evaluation and job preparation more accessible by helping candidates:

- Understand their suitability for job opportunities.
- Identify missing skills and keywords.
- Compare multiple career opportunities.
- Improve resume content.
- Prepare for interviews.
- Make informed career-development decisions.

---

## 🔒 Privacy

CareerLens is designed to analyze the resume and job-description content provided by the user for the application's features. Avoid uploading sensitive personal documents when using a public deployment.

---

## 👩‍💻 Author

**Sakshi Paradkar**

M.Sc. Computer Science Student

[GitHub](https://github.com/sakshiparadkar) · [Live Application](https://careerlens-ai-bysakshi.streamlit.app/)

---

⭐ If you find CareerLens useful, consider giving this repository a star!



## Screenshots

### Homepage
![Homepage](screenshots/homepage.png)

### Resume Analysis
![Resume Analysis](screenshots/resume-analysis.png)

### Job Fit Overview
![Job Fit Overview](screenshots/job-fit-overview.png)

### Job Comparison
![Job Comparison](screenshots/job-comparison.png)

### Job Ranking
![Job Ranking](screenshots/job-ranking.png)

### ATS Keyword Check
![ATS Keyword Check](screenshots/ATS-keyword-check.png)

### Resume Rewriter
![Resume Rewriter](screenshots/resume-rewriter.png)

### Interview Preparation
![Interview Preparation](screenshots/interview-preparation.png)

### Learning Plan
![Learning Plan](screenshots/learning-plan.png)

### Analysis Report
![Analysis Report](screenshots/analysis-report.png)

### Final Table Analysis
![Final Table Analysis](screenshots/final-table-analysis.png)