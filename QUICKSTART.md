# Quick Start Guide

Get the question generation system up and running in 5 minutes!

## Prerequisites

- Python 3.8+ installed
- PostgreSQL 12+ installed and running
- Perplexity API key ([Get one here](https://www.perplexity.ai/settings/api))

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Set Up Database

```bash
# Create database
createdb educational_platform

# Run schema
psql educational_platform < schema.sql
```

Verify the database is set up:
```bash
psql educational_platform -c "SELECT name, level FROM grades ORDER BY level;"
```

You should see grades 1-12 listed.

## Step 3: Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and add your credentials:
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=educational_platform
DB_USER=postgres
DB_PASSWORD=your_password

PERPLEXITY_API_KEY=pplx-xxxxxxxxxxxxx
```

## Step 4: Add Sample Curriculum Data

Run the sample data generator:
```bash
python generate_sample_data.py
```

This creates:
- 5 subjects (Math and Science for Grades 3 & 5, ELA for Grade 3)
- 10 topics
- 19 subtopics

Expected output:
```
Active Subjects: 5
Active Topics: 10
Active Subtopics: 19
Expected Questions (15 per subtopic): 285
```

## Step 5: Generate Questions

### Option A: Generate for All Sample Data
```bash
python question_generator.py
```

This will generate 285 questions (19 subtopics × 15 questions each).

**⏱️ Estimated time: ~45-60 minutes** (10-15 seconds per question)

### Option B: Test with One Subtopic First

Edit `question_generator.py` and modify the SQL query to limit to one subtopic:

```python
# Around line 110, add this WHERE clause
query += """ 
    AND st.name = 'Basic Multiplication Facts'
    LIMIT 1
"""
```

Run again:
```bash
python question_generator.py
```

This generates only 15 questions (~3-4 minutes) for testing.

## Step 6: Review Generated Questions

Check the output file:
```bash
ls -lh question_bank_*.json
```

View a sample:
```bash
head -n 50 question_bank_all_grades_*.json
```

Or compare with the provided sample:
```bash
cat sample_output.json
```

## Step 7: Import to Database

```bash
python db_insert_questions.py question_bank_all_grades_20250212_143000.json
```

Expected output:
```
Validation complete: 285 valid, 0 invalid questions
Successfully inserted: 285
Total questions in database: 285
```

## Verify Your Questions

Check the database:
```bash
psql educational_platform -c "
SELECT 
    g.name as grade,
    s.name as subject,
    COUNT(*) as questions
FROM questions q
JOIN grades g ON q.grade_id = g.id
JOIN subjects s ON q.subject_id = s.id
GROUP BY g.name, g.level, s.name
ORDER BY g.level, s.name;
"
```

## What's Next?

### Add More Curriculum
Edit `generate_sample_data.py` to add your own subjects, topics, and subtopics.

### Generate for Specific Grade
```bash
export GRADE_ID="$(psql educational_platform -t -c "SELECT id FROM grades WHERE level = 3")"
python question_generator.py
```

### Customize Question Generation
Edit the LLM prompt in `question_generator.py` (around line 200) to:
- Change question types
- Adjust difficulty criteria
- Modify Bloom's taxonomy mapping
- Add domain-specific requirements

### Batch Process Multiple Grades
Edit `batch_generate.py` with your grade IDs and run:
```bash
python batch_generate.py
```

## Troubleshooting

### "No subtopics found"
Make sure you ran `generate_sample_data.py` first.

### API Rate Limits
If you hit rate limits, the script will log errors. Wait a few minutes and resume.

### Duplicate Warnings
Normal! The system detects and regenerates duplicates automatically.

### Database Connection Failed
Check that PostgreSQL is running:
```bash
pg_isready
```

## Sample Query Results

Here's what a successful run looks like:

```
Processing subtopic 1/19: Mathematics > Multiplication and Division > Basic Multiplication Facts
Generating question for Basic Multiplication Facts - Difficulty 1, Question 1, Attempt 1
Successfully generated question 1
Generating question for Basic Multiplication Facts - Difficulty 1, Question 2, Attempt 1
Successfully generated question 2
...
Completed subtopic 1/19. Total questions generated: 15
```

## Cost Estimate

With Perplexity Pro API:
- ~285 questions = ~285 API calls
- Average ~1,500 tokens per call
- Total: ~430,000 tokens
- Cost: ~$2.15 (at ~$5 per 1M tokens for Sonar Pro, varies by model)

Adjust based on your actual question count and API pricing.

## Next Steps

1. ✅ Review generated questions for quality
2. ✅ Test questions with students (if applicable)
3. ✅ Iterate on prompts to improve question quality
4. ✅ Scale to full curriculum
5. ✅ Set up automated batch processing

## Support

See `README.md` for comprehensive documentation.

For issues: Create an issue in the repository or contact support.

---

🎉 **Congratulations!** You now have a working question generation system!
