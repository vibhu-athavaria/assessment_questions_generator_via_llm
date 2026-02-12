# Educational Question Generation System - Project Overview

## Executive Summary

This is a production-ready, AI-powered question generation system designed for educational platforms. It generates high-quality assessment questions with comprehensive metadata, implements robust deduplication, and integrates directly with PostgreSQL databases.

**Key Capabilities:**
- Generates 15 questions per subtopic (3 per difficulty level 1-5)
- Uses Perplexity Pro with web search for context-aware, source-backed question generation
- Implements dual-layer deduplication (textual + semantic)
- Includes source citations from reliable educational resources
- Produces JSON outputs ready for database import
- Includes validation, quality checking, and batch processing tools

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interface Layer                      │
├─────────────────────────────────────────────────────────────┤
│  run_workflow.py (Master Orchestrator)                       │
│  batch_generate.py (Batch Processing)                        │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Core Generation Layer                      │
├─────────────────────────────────────────────────────────────┤
│  question_generator.py                                       │
│   ├─ Database Integration (PostgreSQL)                       │
│   ├─ LLM Integration (Perplexity Pro with Web Search)        │
│   ├─ Source Citation Extraction                              │
│   ├─ Deduplication Engine                                    │
│   └─ JSON Export                                             │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Quality & Import Layer                     │
├─────────────────────────────────────────────────────────────┤
│  validate_questions.py (Quality Assurance)                   │
│  db_insert_questions.py (Database Import)                    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      Data Layer                              │
├─────────────────────────────────────────────────────────────┤
│  PostgreSQL Database                                         │
│   ├─ Curriculum Structure (Grades → Subjects → Topics)       │
│   └─ Question Bank                                           │
└─────────────────────────────────────────────────────────────┘
```

## File Structure & Components

### Core Scripts

#### 1. `question_generator.py` (Main Generator)
**Purpose:** Generate questions using AI and database integration

**Key Classes:**
- `Question`: Data class for question objects
- `QuestionGenerator`: Main generation engine

**Key Methods:**
- `fetch_curriculum_structure()`: Retrieves topics/subtopics from DB
- `generate_question_with_llm()`: Calls Claude API for question generation
- `create_canonical_form()`: Normalizes text for deduplication
- `create_problem_signature()`: Creates semantic hash
- `is_duplicate()`: Checks for duplicates
- `generate_questions_for_subtopic()`: Generates 15 questions per subtopic
- `export_to_json()`: Saves question bank to JSON

**Configuration:**
- Uses environment variables for DB and API credentials
- Customizable difficulty levels and question counts
- Modular prompt templates

---

#### 2. `db_insert_questions.py` (Database Importer)
**Purpose:** Batch import generated questions into PostgreSQL

**Key Classes:**
- `QuestionImporter`: Handles bulk insertions

**Key Features:**
- Batch processing (100 questions per transaction)
- Validation before insertion
- Conflict handling (ON CONFLICT DO NOTHING)
- Transaction support with rollback
- Statistics reporting

**Usage:**
```bash
python db_insert_questions.py question_bank_all_grades_20250212.json
```

---

#### 3. `validate_questions.py` (Quality Validator)
**Purpose:** Analyze question quality and detect issues

**Validation Checks:**
- Required fields completeness
- Difficulty distribution balance
- Question text length
- Multiple choice options validity
- Bloom's taxonomy compliance
- Hint quality
- Duplicate detection
- Learning objectives presence

**Output:**
- Console report with statistics
- Detailed JSON report for review

**Usage:**
```bash
python validate_questions.py question_bank_all_grades_20250212.json
```

---

#### 4. `run_workflow.py` (Master Orchestrator)
**Purpose:** Execute complete end-to-end workflow

**Workflow Steps:**
1. Environment validation
2. Database connection check
3. Optional: Sample data generation
4. Question generation
5. Quality validation
6. Database import

**Features:**
- Command-line arguments for flexibility
- Error handling and rollback
- Progress tracking
- Execution time reporting

**Usage:**
```bash
# Full workflow
python run_workflow.py --setup-sample-data

# Specific grade only
python run_workflow.py --grade-id "uuid-here"

# Skip import (just generate JSON)
python run_workflow.py --skip-import
```

---

#### 5. `batch_generate.py` (Batch Processor)
**Purpose:** Generate questions for multiple grades in sequence

**Features:**
- Configurable grade list
- Individual grade tracking
- Success/failure reporting
- Results summary JSON

**Configuration:**
Edit the `grade_configs` list in the script:
```python
grade_configs = [
    {'id': 'uuid-1', 'name': 'Grade 3'},
    {'id': 'uuid-2', 'name': 'Grade 5'},
]
```

---

#### 6. `generate_sample_data.py` (Sample Data Generator)
**Purpose:** Create demo curriculum for testing

**Generates:**
- Subjects for Grades 3 and 5
  - Mathematics
  - Science  
  - English Language Arts
- Multiple topics per subject
- Subtopics for each topic (19 total)

**Expected Output:**
- 5 subjects
- 10 topics
- 19 subtopics
- 285 potential questions (19 × 15)

---

### Supporting Files

#### `schema.sql`
Complete PostgreSQL schema with:
- Tables: grades, subjects, topics, subtopics, questions
- Indexes for performance
- Triggers for updated_at timestamps
- Sample grade data (Grades 1-12)

#### `requirements.txt`
Python dependencies:
- `psycopg2-binary`: PostgreSQL adapter
- `anthropic`: Claude API client
- `python-dotenv`: Environment variable management

#### `.env.example`
Template for environment configuration:
- Database credentials
- Anthropic API key
- Optional filters (grade_id)

#### `README.md`
Comprehensive documentation with:
- Installation instructions
- Usage examples
- Configuration guide
- Troubleshooting tips
- Best practices

#### `QUICKSTART.md`
Step-by-step guide to get running in 5 minutes

#### `sample_output.json`
Example questions showing expected JSON format

---

## Database Schema

### Hierarchy

```
Grades (1-12)
  └─ Subjects (Math, Science, ELA, etc.)
      └─ Topics (Multiplication, Fractions, etc.)
          └─ Subtopics (Basic Facts, Multi-digit, etc.)
              └─ Questions (15 per subtopic)
```

### Question Table Fields

**Identifiers:**
- `subject_id`, `topic_id`, `subtopic_id`, `grade_id` (UUIDs)

**Core Content:**
- `question_text`: The actual question
- `question_type`: multiple_choice, true_false, etc.
- `options`: JSONB of answer choices
- `correct_answer`: The right answer

**Metadata:**
- `difficulty_level`: 1-5 scale
- `bloom_taxonomy_level`: Remember, Understand, Apply, etc.
- `estimated_time_seconds`: Expected completion time

**Educational:**
- `learning_objectives`: Text array
- `explanation`: Why the answer is correct
- `hints`: JSONB with progressive hints

**Deduplication:**
- `canonical_form`: Normalized question text
- `problem_signature`: JSONB semantic hash

**Status:**
- `is_active`: Boolean flag
- `meta_tags`: JSONB metadata
- `prerequisite_topic_ids`: UUID array

---

## Question Generation Process

### Step-by-Step Flow

1. **Fetch Curriculum**
   - Query database for active subtopics
   - Retrieve parent topic, subject, grade info
   - Apply optional filters (grade_id)

2. **For Each Subtopic** (×19 in sample)
   
   **For Each Difficulty Level** (1-5):
   
   **For Each Question** (×3 per level):
   
   a. **Generate with LLM**
      - Craft contextual prompt with:
        - Grade level
        - Subject/topic/subtopic names
        - Difficulty requirements
        - Bloom's taxonomy guidance
      - Call Claude API
      - Parse JSON response
   
   b. **Validate Response**
      - Check all required fields present
      - Verify answer in options
      - Ensure proper format
   
   c. **Check Duplicates**
      - Create canonical form (normalized text)
      - Create problem signature (semantic hash)
      - Compare against existing questions
      - If duplicate: regenerate (up to 5 attempts)
   
   d. **Register Question**
      - Add to in-memory question bank
      - Track canonical form & signature
      - Log progress

3. **Export to JSON**
   - Convert Question objects to dictionaries
   - Save with timestamp
   - Generate statistics

### Deduplication Strategy

**Two-Layer Approach:**

**Layer 1: Canonical Form (Text-based)**
```python
"What is 7 × 8?" 
→ "what 7 8"  # Normalized

"Calculate the product of 7 and 8"
→ "calculate product 7 8"  # Different
```

**Layer 2: Problem Signature (Semantic)**
```python
{
  "type": "multiple_choice",
  "difficulty": 1,
  "concept_hash": "a3f5e9b2c1d4",
  "bloom_level": "Remember",
  "num_options": 4
}
```

Both must be unique to avoid duplicates.

---

## LLM Prompt Strategy

### Prompt Structure

```
Generate an educational assessment question with specifications:

Subject: [Mathematics]
Topic: [Multiplication and Division]
Subtopic: [Basic Multiplication Facts]
Grade: [Grade 3 (Level 3)]
Difficulty Level: [1] (on scale 1-5)

Return ONLY valid JSON with structure:
{
  "question_text": "...",
  "question_type": "multiple_choice",
  "options": {...},
  "correct_answer": "...",
  "bloom_taxonomy_level": "...",
  "estimated_time_seconds": ...,
  "learning_objectives": [...],
  "explanation": "...",
  "hints": {...},
  "meta_tags": {...}
}

Difficulty guidance:
- Level 1: Basic recall, definitions
- Level 2: Understanding, simple application
- Level 3: Application in new contexts
- Level 4: Analysis, complex scenarios
- Level 5: Synthesis, novel problems
```

### Bloom's Taxonomy Mapping

**Level 1-2:** Remember, Understand
**Level 3:** Apply, Analyze  
**Level 4:** Analyze, Evaluate
**Level 5:** Evaluate, Create

---

## Validation & Quality Control

### Automated Checks

1. **Field Completeness**: All required fields present
2. **Data Types**: Correct types (int, string, array, etc.)
3. **Range Validation**: Difficulty 1-5, time > 0
4. **Option Validity**: 4 unique choices, answer in options
5. **Hint Structure**: 3 progressive hints
6. **Taxonomy Compliance**: Valid Bloom's level
7. **Length Checks**: Question not too short/long
8. **Duplicate Detection**: No canonical/signature matches

### Quality Metrics

- **Difficulty Balance**: Even distribution across levels
- **Question Diversity**: Varied concepts within subtopic
- **Educational Value**: Clear learning objectives
- **Hint Quality**: Progressive without revealing answer
- **Explanation Clarity**: Helps students understand

---

## Performance & Scalability

### Generation Speed
- **Per Question**: ~10-15 seconds (API latency)
- **Per Subtopic**: ~3-4 minutes (15 questions)
- **Sample Dataset**: ~60-90 minutes (19 subtopics, 285 questions)

### Database Performance
- **Batch Insert**: ~1000 questions/second
- **Indexes**: Optimized for filtering by grade/subject/topic
- **Deduplication**: Unique constraint on canonical_form + subtopic + difficulty

### Cost Estimates (Perplexity API)
- **Per Question**: ~1,500 tokens (~$0.0075)
- **285 Questions**: ~430K tokens (~$2.15)
- **1,000 Questions**: ~1.5M tokens (~$7.50)

*Note: Costs vary by model and pricing tier*

---

## Customization Points

### 1. Question Types
Extend beyond multiple choice:
```python
question_types = [
    "multiple_choice",
    "true_false", 
    "short_answer",
    "fill_in_blank",
    "matching",
    "essay"
]
```

### 2. Difficulty Levels
Adjust scale or criteria:
```python
# Change to 1-10 scale
difficulty_levels = range(1, 11)

# Modify prompt guidance
difficulty_descriptions = {
    1: "Very basic recall",
    5: "Basic application",
    10: "Expert-level synthesis"
}
```

### 3. Questions Per Level
```python
questions_per_difficulty = 5  # Instead of 3
# Generates 25 questions per subtopic (5 levels × 5)
```

### 4. LLM Model
```python
model = "claude-opus-4-20250514"  # Higher quality
# or
model = "claude-haiku-4-20251001"  # Faster, cheaper
```

### 5. Subject-Specific Templates
Create specialized prompts for:
- Math (with LaTeX support)
- Science (with diagrams)
- Language Arts (with passages)
- History (with timelines)

---

## Error Handling

### Graceful Degradation

**API Failures:**
- Retry with exponential backoff
- Log failed questions
- Continue with remaining subtopics

**Database Issues:**
- Transaction rollback on batch failure
- Detailed error logging
- Preserve JSON output for manual review

**Duplicate Detection:**
- Max 5 regeneration attempts
- Log excessive duplicates
- Flag narrow subtopics for review

---

## Best Practices

### 1. Start Small
Test with 1-2 subtopics before full generation

### 2. Review Samples
Manually check first few questions for quality

### 3. Iterate on Prompts
Refine based on generated output

### 4. Monitor API Usage
Track costs and rate limits

### 5. Version Control
Keep JSON outputs for historical reference

### 6. Regular Validation
Run quality checks before database import

### 7. Backup Database
Before bulk insertions

---

## Troubleshooting Guide

### Common Issues

**"No subtopics found"**
- Run `generate_sample_data.py`
- Check `is_active = true` on all records
- Verify grade_id filter is valid

**"API key not set"**
- Create `.env` from `.env.example`
- Add valid Anthropic API key
- Check file is in working directory

**Excessive duplicate warnings**
- Subtopic may be too narrow
- Increase regeneration attempts
- Review subtopic definitions

**Database connection errors**
- Ensure PostgreSQL is running: `pg_isready`
- Verify credentials in `.env`
- Check database exists

**JSON parse errors**
- LLM returned invalid JSON
- Check for markdown code blocks in response
- Increase max_tokens if truncated

---

## Future Enhancements

### Potential Features

1. **Multi-Language Support**: Generate questions in multiple languages
2. **Adaptive Difficulty**: Adjust based on student performance
3. **Image Generation**: Create diagrams for visual questions
4. **Peer Review**: Crowdsource question validation
5. **Analytics Dashboard**: Track question usage and effectiveness
6. **A/B Testing**: Compare question variants
7. **Auto-Tagging**: ML-based metadata enrichment
8. **Export Formats**: GIFT, QTI, Moodle XML

---

## License & Attribution

[Your License Here]

**Built With:**
- Perplexity Pro API (with web search)
- PostgreSQL
- Python 3.8+

**Author:** [Your Name]
**Version:** 1.0.0
**Last Updated:** February 2025

---

## Support & Contributing

**Issues:** [GitHub Issues Link]
**Email:** [your-email@example.com]
**Documentation:** See README.md

**Contributing:**
1. Fork the repository
2. Create feature branch
3. Submit pull request

---

*This system is designed for educational platforms and can be adapted for various assessment needs. The modular architecture allows for easy customization and scaling.*
