# 🔎 CareerLens – AI-Powered Resume & Job Matching System

**Understand Your Fit. Identify Your Gaps. Build Your Career.**

CareerLens is an AI-powered resume analysis and job matching application that helps job seekers evaluate their compatibility with job descriptions, identify skill gaps, and make informed career decisions.

Built using Python, Streamlit, and Retrieval-Augmented Generation (RAG), CareerLens combines semantic and keyword-based retrieval to find relevant resume evidence and provide meaningful job compatibility insights.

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

### 🎯 1. Job Fit Analysis
- Analyze resumes against specific job descriptions.
- Calculate overall job-fit scores.
- Identify matched, weak, and missing skills.
- Display supporting resume evidence.
- Evaluate mandatory skill coverage.

### ⚖️ 2. Compare Jobs
- Compare multiple job descriptions.
- Rank opportunities based on resume compatibility.
- Identify missing mandatory skills.
- Visualize job-fit comparisons.

### 🤖 3. ATS Keyword Analysis
- Identify keywords present in the resume.
- Detect missing job-related keywords.
- Provide suggestions for improving resume compatibility.

### ✍️ 4. Resume Rewriter & Interview Preparation
- Rewrite resume bullet points using existing resume information.
- Generate job-specific interview questions.
- Retrieve relevant resume sections as supporting context.

### 📚 5. Personalized Learning Plan
- Identify skills that need improvement.
- Recommend topics to learn.
- Suggest skill-based mini-projects and learning resources.

### 📊 6. Job Market Insights
- Analyze multiple job descriptions.
- Identify frequently demanded skills.
- Compare job market requirements with resume skills.
- Highlight important skill gaps.

### 📄 7. PDF Reports
- Generate downloadable job analysis reports.
- Include skill breakdowns, job-fit scores, and recommendations.

---

## 🧠 How CareerLens Works

CareerLens follows a Retrieval-Augmented Generation (RAG) workflow with hybrid information retrieval.

1. **Resume Upload:** Accepts PDF and TXT resumes.
2. **Text Extraction:** Extracts and processes resume content.
3. **Chunking:** Divides resume content into smaller overlapping sections.
4. **Hybrid Retrieval:** Combines FAISS vector search and BM25 keyword retrieval.
5. **Job Description Analysis:** Compares job requirements with relevant resume evidence.
6. **Skill Evaluation:** Classifies skills into matched, weak, and missing categories.
7. **Results Generation:** Produces job-fit scores, skill-gap insights, learning recommendations, and reports.

### 🔍 Hybrid Retrieval Approach

| Technology | Purpose |
|---|---|
| FAISS | Semantic similarity search using vector embeddings |
| BM25 | Keyword-based information retrieval |
| Hybrid Retrieval | Combines semantic and keyword search |
| RAG | Retrieves relevant document context to support analysis and generated outputs |

---

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit, HTML, CSS |
| Data Processing | Pandas |
| AI & Information Retrieval | RAG, FAISS, BM25, Text Embeddings |
| Retrieval Approach | Hybrid Retrieval |
| Data Visualization | Plotly |
| PDF Reporting | ReportLab |
| Version Control | Git, GitHub |

---

## 📁 Project Structure

```text
CareerLens/
│
├── app.py
│
├── src/
│   ├── analyzer.py
│   ├── ats.py
│   ├── chunker.py
│   ├── retriever.py
│   ├── scoring.py
│   ├── compare.py
│   ├── skills.py
│   ├── loader.py
│   ├── report.py
│   └── errors.py
│
├── ui/
│   ├── charts.py
│   ├── components.py
│   └── styles.py
│
├── eval/
│   └── sample_resume.txt
│
├── screenshots/
│   ├── 01-homepage.png
│   ├── 02-resume-analysis.png
│   ├── 03-job-comparison.png
│   ├── 04-ats-keyword-check.png
│   ├── 05-resume-rewriter.png
│   └── 06-analysis-report.png
│
├── requirements.txt
└── README.md
```

---

## ⚙️ Installation & Setup

### Prerequisites
- Python 3.10 or later
- Git

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/careerlens-ai.git
```

### 2. Navigate to the project directory

```bash
cd careerlens-ai
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the environment

**Windows:**
```bash
venv\Scripts\activate
```

**Mac/Linux:**
```bash
source venv/bin/activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the application

```bash
python -m streamlit run app.py
```

The application will open in your default web browser.

---

## 🎯 Project Objective

The goal of CareerLens is to simplify job preparation through evidence-based resume analysis, intelligent job matching, and personalized skill-gap recommendations.

It aims to bridge the gap between candidate qualifications and employer expectations by making career preparation more structured and actionable.

---

## 🔒 Privacy Note

Resume files are processed within the application session. Avoid uploading sensitive personal documents when using publicly accessible demo deployments.

---

**Developed with Python, RAG, and a passion for building practical AI-powered solutions.** 🔎
