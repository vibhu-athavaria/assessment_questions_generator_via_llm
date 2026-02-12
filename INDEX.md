# Educational Question Generation System - File Index

## 📦 Deliverables Overview

This package contains a complete, production-ready question generation system powered by **Perplexity Pro API**. All files are ready to use immediately.

✨ **NEW**: Questions now include source citations from reliable educational resources, thanks to Perplexity's web search integration!

---

## 📚 Documentation Files

### 1. **PROJECT_OVERVIEW.md** ⭐ START HERE
Complete system architecture, technical details, and design decisions.
- System architecture diagrams
- Component explanations
- Database schema details
- Performance metrics
- Customization guide

### 2. **README.md**
Comprehensive usage documentation
- Installation instructions
- Configuration guide
- Usage examples
- Troubleshooting tips
- Best practices

### 3. **QUICKSTART.md**
Get running in 5 minutes
- Step-by-step setup
- Quick test run
- Sample data generation
- Verification steps

### 4. **PERPLEXITY_INTEGRATION.md** ⚡ NEW
Complete guide to Perplexity Pro integration
- What changed from Anthropic Claude
- Benefits of web search and source citations
- Migration guide
- API configuration
- Source extraction details

---

## 🔧 Core Scripts (Production Ready)

### 1. **question_generator.py** (Main Generator - 21KB)
The heart of the system. Generates questions using AI.

**What it does:**
- Connects to PostgreSQL database
- Fetches curriculum structure (grades → subjects → topics → subtopics)
- Calls Anthropic Claude API to generate questions
- Implements dual-layer deduplication
- Exports question bank to JSON

**Usage:**
```bash
python question_generator.py
```

**Output:** `question_bank_all_grades_TIMESTAMP.json`

---

### 2. **db_insert_questions.py** (Database Importer - 9.9KB)
Batch imports generated questions into PostgreSQL.

**What it does:**
- Validates questions before insertion
- Batch processing (100 questions per transaction)
- Handles duplicates with conflict resolution
- Provides insertion statistics

**Usage:**
```bash
python db_insert_questions.py question_bank_all_grades_20250212.json
```

---

### 3. **validate_questions.py** (Quality Checker - 17KB)
Analyzes question quality and detects issues.

**What it does:**
- Validates all required fields
- Checks difficulty distribution
- Verifies option validity
- Detects duplicates
- Generates quality reports

**Usage:**
```bash
python validate_questions.py question_bank_all_grades_20250212.json
```

**Output:** Console report + `question_bank_*_validation.json`

---

### 4. **run_workflow.py** (Master Orchestrator - 9.5KB) ⚡
Executes the complete end-to-end workflow.

**What it does:**
- Validates environment configuration
- Tests database connection
- Optionally generates sample data
- Runs question generation
- Validates output quality
- Imports to database

**Usage:**
```bash
# Full workflow with sample data
python run_workflow.py --setup-sample-data

# Specific grade only
python run_workflow.py --grade-id "uuid-here"

# Skip database import (just generate JSON)
python run_workflow.py --skip-import
```

---

### 5. **batch_generate.py** (Batch Processor - 4.7KB)
Generates questions for multiple grades sequentially.

**What it does:**
- Processes multiple grades in order
- Tracks success/failure per grade
- Generates summary report

**Setup Required:**
Edit the script to add your grade UUIDs:
```python
grade_configs = [
    {'id': 'uuid-1', 'name': 'Grade 3'},
    {'id': 'uuid-2', 'name': 'Grade 5'},
]
```

**Usage:**
```bash
python batch_generate.py
```

---

### 6. **generate_sample_data.py** (Demo Data Creator - 12KB)
Creates sample curriculum structure for testing.

**What it does:**
- Adds 5 subjects (Math, Science, ELA for Grades 3 & 5)
- Creates 10 topics
- Creates 19 subtopics
- Ready for immediate question generation

**Usage:**
```bash
python generate_sample_data.py
```

**Output:** 285 potential questions (19 subtopics × 15 questions each)

---

## 🗄️ Database Files

### **schema.sql** (5.8KB)
Complete PostgreSQL database schema.

**Contains:**
- Table definitions (grades, subjects, topics, subtopics, questions)
- Indexes for performance
- Triggers for timestamp management
- Sample grade data (Grades 1-12)

**Setup:**
```bash
createdb educational_platform
psql educational_platform < schema.sql
```

---

## ⚙️ Configuration Files

### **env.example**
Template for environment variables.

**Required Settings:**
- Database credentials (host, port, name, user, password)
- Perplexity API key (get from perplexity.ai/settings/api)
- Optional: Grade filter

**Setup:**
```bash
cp env.example .env
# Edit .env with your actual credentials
```

---

### **requirements.txt** (62 bytes)
Python dependencies.

**Contains:**
- psycopg2-binary (PostgreSQL adapter)
- anthropic (Claude API client)
- python-dotenv (Environment management)

**Install:**
```bash
pip install -r requirements.txt
```

---

## 📄 Sample Files

### **sample_output.json** (8.5KB)
Example questions showing expected JSON format.

**Contains:**
- 5 complete example questions
- Shows all required fields
- Demonstrates different difficulty levels
- Illustrates proper structure

**Use this to:**
- Understand output format
- Validate your own output
- Test database import

---

## 🚀 Quick Start Workflow

### For First-Time Users:

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set Up Database**
   ```bash
   createdb educational_platform
   psql educational_platform < schema.sql
   ```

3. **Configure Environment**
   ```bash
   cp env.example .env
   # Add your Perplexity API key and DB credentials
   ```

4. **Run Complete Workflow**
   ```bash
   python run_workflow.py --setup-sample-data
   ```

**Expected Time:** ~60-90 minutes (generates 285 questions)

**Expected Cost:** ~$2.15 in API usage (Perplexity Pro)

---

### For Testing (Fast):

```bash
# Generate sample data only
python generate_sample_data.py

# Generate questions for ONE subtopic (15 questions, ~3 minutes)
# Edit question_generator.py line 110 to add: AND st.name = 'Basic Multiplication Facts' LIMIT 1
python question_generator.py

# Validate output
python validate_questions.py question_bank_*.json

# Import to database
python db_insert_questions.py question_bank_*.json
```

---

## 📊 File Dependencies

```
run_workflow.py
    ├─ Calls: generate_sample_data.py (optional)
    ├─ Calls: question_generator.py
    │   └─ Requires: schema.sql (database)
    │   └─ Requires: env.example → .env (config)
    │   └─ Requires: requirements.txt (dependencies)
    ├─ Calls: validate_questions.py
    └─ Calls: db_insert_questions.py

batch_generate.py
    └─ Calls: question_generator.py (multiple times)

sample_output.json
    └─ Reference for format validation
```

---

## 💡 Tips for Success

### ✅ Do:
- Start with `QUICKSTART.md` for fastest setup
- Read `PROJECT_OVERVIEW.md` for deep understanding
- Test with sample data before full production run
- Review generated questions manually at first
- Keep JSON outputs as backups

### ❌ Don't:
- Skip database setup (schema.sql)
- Forget to set ANTHROPIC_API_KEY
- Run full generation without testing first
- Import without validating first
- Delete JSON files immediately

---

## 🔍 File Sizes Summary

```
Total Package Size: ~120KB

Documentation:  ~32KB
    PROJECT_OVERVIEW.md:  17KB
    README.md:            10KB
    QUICKSTART.md:         5KB

Scripts:        ~75KB
    question_generator.py:     21KB
    validate_questions.py:     17KB
    generate_sample_data.py:   12KB
    db_insert_questions.py:    10KB
    run_workflow.py:            9KB
    batch_generate.py:          5KB

Data/Config:    ~15KB
    sample_output.json:    9KB
    schema.sql:            6KB
    env.example:          <1KB
    requirements.txt:     <1KB
```

---

## 📞 Support

**Getting Started:** Read `QUICKSTART.md`  
**Detailed Docs:** Read `README.md`  
**Architecture:** Read `PROJECT_OVERVIEW.md`  
**Issues:** Check troubleshooting sections in docs

---

## ✨ What You Can Do With This System

✅ Generate thousands of assessment questions  
✅ Customize for any educational domain  
✅ Integrate with existing educational platforms  
✅ Scale from single classroom to entire school district  
✅ Export to any format (JSON provided, easy to convert)  
✅ Maintain quality with automated validation  
✅ Track question metadata and learning objectives  

---

**Version:** 1.0.0  
**Last Updated:** February 2025  
**License:** [Your License]

🎉 **You're all set! Happy question generating!**
