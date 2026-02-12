# Educational Question Generation System

A comprehensive Python-based system for generating high-quality educational assessment questions using AI, with robust deduplication, database integration, and batch processing capabilities.

## Features

- 🤖 **AI-Powered Generation**: Uses Perplexity Pro to generate contextually appropriate questions with web search
- 🔍 **Source Citations**: Questions backed by reliable educational sources and current information
- 📊 **Comprehensive Metadata**: Each question includes learning objectives, explanations, hints, and taxonomic classification
- 🔍 **Advanced Deduplication**: Dual-layer deduplication using canonical forms and semantic signatures
- 📚 **Curriculum Aligned**: Questions organized by grade, subject, topic, and subtopic
- 🎯 **Difficulty Scaling**: Generates 3 questions per difficulty level (1-5) for each subtopic
- 💾 **Database Integration**: Direct PostgreSQL integration with transaction support
- 📈 **Batch Processing**: Efficient batch insertion with error handling
- 📋 **JSON Export**: Outputs complete question banks in JSON format

## System Requirements

- Python 3.8+
- PostgreSQL 12+
- Perplexity API access

## Installation

### 1. Clone or Download the Project

```bash
git clone <repository-url>
cd question-generation-system
```

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 3. Set Up Database

Create your PostgreSQL database and run the schema:

```bash
createdb educational_platform
psql educational_platform < schema.sql
```

### 4. Configure Environment Variables

Copy the example environment file and configure it:

```bash
cp .env.example .env
```

Edit `.env` with your actual credentials:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=educational_platform
DB_USER=postgres
DB_PASSWORD=your_password

PERPLEXITY_API_KEY=pplx-xxxxx
```

## Database Setup

Before generating questions, you need to populate your database with the curriculum structure:

```sql
-- 1. Grades are pre-populated by schema.sql

-- 2. Add subjects for each grade
INSERT INTO subjects (grade_id, name, code) VALUES
    ((SELECT id FROM grades WHERE level = 3), 'Mathematics', 'MATH3'),
    ((SELECT id FROM grades WHERE level = 3), 'Science', 'SCI3'),
    ((SELECT id FROM grades WHERE level = 3), 'English Language Arts', 'ELA3');

-- 3. Add topics for each subject
INSERT INTO topics (subject_id, name, sequence_order) VALUES
    ((SELECT id FROM subjects WHERE code = 'MATH3'), 'Multiplication and Division', 1),
    ((SELECT id FROM subjects WHERE code = 'MATH3'), 'Fractions', 2),
    ((SELECT id FROM subjects WHERE code = 'MATH3'), 'Geometry', 3);

-- 4. Add subtopics for each topic
INSERT INTO subtopics (topic_id, name, sequence_order) VALUES
    ((SELECT id FROM topics WHERE name = 'Multiplication and Division'), 'Basic Multiplication Facts', 1),
    ((SELECT id FROM topics WHERE name = 'Multiplication and Division'), 'Multi-digit Multiplication', 2),
    ((SELECT id FROM topics WHERE name = 'Multiplication and Division'), 'Division with Remainders', 3);
```

## Usage

### Generate Questions for All Grades

```bash
python question_generator.py
```

This will:
- Connect to your database
- Fetch all active subtopics across all grades
- Generate 15 questions (3 per difficulty level) for each subtopic
- Output a JSON file: `question_bank_all_grades_TIMESTAMP.json`

### Generate Questions for a Specific Grade

Set the `GRADE_ID` environment variable:

```bash
export GRADE_ID="<uuid-of-grade-3>"
python question_generator.py
```

Or add it to your `.env` file:

```env
GRADE_ID=550e8400-e29b-41d4-a716-446655440000
```

### Insert Generated Questions into Database

After generation, import the JSON into your database:

```bash
python db_insert_questions.py question_bank_all_grades_20250212_143000.json
```

This will:
- Validate all questions
- Insert them in batches with transaction support
- Skip duplicates automatically
- Provide detailed statistics

## Question Structure

Each generated question includes:

```json
{
  "subject_id": "uuid",
  "topic_id": "uuid",
  "subtopic_id": "uuid",
  "grade_id": "uuid",
  "question_text": "What is 7 × 8?",
  "question_type": "multiple_choice",
  "options": {
    "A": "54",
    "B": "56",
    "C": "63",
    "D": "64"
  },
  "correct_answer": "B",
  "difficulty_level": 1,
  "bloom_taxonomy_level": "Remember",
  "estimated_time_seconds": 30,
  "learning_objectives": [
    "Recall basic multiplication facts for single-digit numbers",
    "Apply multiplication to solve problems"
  ],
  "explanation": "7 × 8 = 56. This is a basic multiplication fact...",
  "hints": {
    "hint1": "Think about counting by 7s eight times",
    "hint2": "7 × 8 is the same as 8 × 7",
    "hint3": "The answer is between 50 and 60"
  },
  "canonical_form": "what 7 8",
  "problem_signature": {
    "type": "multiple_choice",
    "difficulty": 1,
    "concept_hash": "a3f5e9b2c1d4",
    "bloom_level": "Remember",
    "num_options": 4
  },
  "is_active": true,
  "meta_tags": {
    "cognitive_level": "factual",
    "question_format": "direct",
    "real_world_application": false
  },
  "prerequisite_topic_ids": []
}
```

## Difficulty Levels

The system generates questions across 5 difficulty levels:

- **Level 1**: Basic recall, definitions, simple identification
- **Level 2**: Understanding, explaining, simple application
- **Level 3**: Application in new contexts, analysis of relationships
- **Level 4**: Analysis, comparison, evaluation of complex scenarios
- **Level 5**: Synthesis, creation, solving novel problems

## Bloom's Taxonomy Mapping

Questions are classified using Bloom's Taxonomy:

- **Remember**: Recall facts and basic concepts
- **Understand**: Explain ideas or concepts
- **Apply**: Use information in new situations
- **Analyze**: Draw connections among ideas
- **Evaluate**: Justify a decision or course of action
- **Create**: Produce new or original work

## Deduplication

The system uses two-layer deduplication:

1. **Canonical Form**: Normalized text comparison
   - Removes punctuation, extra whitespace
   - Converts to lowercase
   - Filters common words
   
2. **Problem Signature**: Semantic/structural matching
   - Question type
   - Difficulty level
   - Concept hash
   - Bloom's level
   - Number of options

Questions are regenerated if duplicates are detected (up to 5 attempts).

## Advanced Configuration

### Custom Question Types

Modify the LLM prompt in `question_generator.py` to support additional question types:

```python
"question_type": "multiple_choice|true_false|short_answer|fill_in_blank|matching|essay"
```

### Adjust Questions Per Difficulty

Change the default (3 questions per level):

```python
generator.generate_questions_for_subtopic(
    subtopic_data, 
    questions_per_difficulty=5  # Generate 5 instead of 3
)
```

### Filter by Subject or Topic

Modify the SQL query in `fetch_curriculum_structure()`:

```python
query = """
    SELECT ...
    WHERE st.is_active = true 
    AND s.code = 'MATH3'  -- Filter for specific subject
    ...
"""
```

## Output Files

The system generates timestamped JSON files:

```
question_bank_all_grades_20250212_143000.json
question_bank_grade_550e8400_20250212_150000.json
```

## Logging

The system provides detailed logging:

- Database connections
- Generation progress
- Duplicate detection
- Success/failure statistics
- Error messages

Logs are output to console. To save to file:

```bash
python question_generator.py > generation.log 2>&1
```

## Error Handling

The system handles:

- Database connection failures
- API rate limits and errors
- Invalid JSON responses
- Missing database records
- Duplicate detection failures
- Transaction rollbacks

## Performance

### Generation Speed

- ~10-15 seconds per question (API call time)
- ~3-4 minutes per subtopic (15 questions)
- Parallel processing not implemented (to respect API limits)

### Database Insertion

- Batch size: 100 questions per transaction
- Conflict handling: ON CONFLICT DO NOTHING
- Average insertion: ~1000 questions/second

## Best Practices

1. **Start Small**: Test with one grade/subject before full generation
2. **Monitor API Usage**: Anthropic API has rate limits
3. **Review Samples**: Check generated questions for quality
4. **Backup Database**: Before bulk insertions
5. **Version Control**: Keep JSON outputs for reference
6. **Iterate**: Refine prompts based on output quality

## Troubleshooting

### "No subtopics found"
- Ensure database is populated with curriculum structure
- Check that `is_active = true` on all records

### "API key not set"
- Set `PERPLEXITY_API_KEY` in `.env` file
- Ensure `.env` is in the same directory

### "Duplicate detected" warnings
- Normal behavior, system will regenerate
- If excessive, check if subtopic content is too narrow

### Database connection errors
- Verify PostgreSQL is running
- Check credentials in `.env`
- Ensure database exists

## File Structure

```
question-generation-system/
├── question_generator.py      # Main generation script
├── db_insert_questions.py     # Database insertion utility
├── requirements.txt           # Python dependencies
├── schema.sql                 # Database schema
├── .env.example              # Environment template
├── README.md                 # This file
└── output/                   # Generated JSON files (created at runtime)
```

## License

[Your License Here]

## Support

For issues or questions:
- Create an issue in the repository
- Contact: [your-email@example.com]

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request

## Acknowledgments

- Anthropic Claude API for question generation
- PostgreSQL for robust data storage
- Python community for excellent libraries
