"""
Question Generation System for Educational Platform
Generates assessment questions with comprehensive metadata and deduplication
Uses Perplexity Pro API for source-backed question generation
"""

import os
import json
import hashlib
import re
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor, Json
from openai import OpenAI
from dataclasses import dataclass, asdict
from uuid import UUID
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class Question:
    """Data class representing a complete question object"""
    subject_id: str
    topic_id: str
    subtopic_id: str
    grade_id: str
    question_text: str
    question_type: str
    options: Dict[str, Any]
    correct_answer: str
    difficulty_level: int
    bloom_taxonomy_level: str
    estimated_time_seconds: int
    learning_objectives: List[str]
    explanation: str
    hints: Dict[str, str]
    canonical_form: str
    problem_signature: Dict[str, Any]
    sources: List[Dict[str, str]] = None  # NEW: Perplexity source citations
    is_active: bool = True
    meta_tags: Dict[str, Any] = None
    prerequisite_topic_ids: List[str] = None

    def __post_init__(self):
        if self.meta_tags is None:
            self.meta_tags = {}
        if self.prerequisite_topic_ids is None:
            self.prerequisite_topic_ids = []
        if self.sources is None:
            self.sources = []

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'subject_id': self.subject_id,
            'topic_id': self.topic_id,
            'subtopic_id': self.subtopic_id,
            'grade_id': self.grade_id,
            'question_text': self.question_text,
            'question_type': self.question_type,
            'options': self.options,
            'correct_answer': self.correct_answer,
            'difficulty_level': self.difficulty_level,
            'bloom_taxonomy_level': self.bloom_taxonomy_level,
            'estimated_time_seconds': self.estimated_time_seconds,
            'learning_objectives': self.learning_objectives,
            'explanation': self.explanation,
            'hints': self.hints,
            'canonical_form': self.canonical_form,
            'problem_signature': self.problem_signature,
            'sources': self.sources,
            'is_active': self.is_active,
            'meta_tags': self.meta_tags,
            'prerequisite_topic_ids': self.prerequisite_topic_ids
        }


class QuestionGenerator:
    """Main class for generating educational assessment questions"""

    def __init__(self, db_config: Dict[str, str], perplexity_api_key: str):
        self.db_config = db_config
        # Initialize Perplexity API client (OpenAI-compatible)
        self.client = OpenAI(
            api_key=perplexity_api_key,
            base_url="https://api.perplexity.ai"
        )
        self.conn = None
        self.question_bank: List[Question] = []
        self.canonical_forms_set = set()
        self.problem_signatures_set = set()

    def connect_db(self):
        """Establish database connection"""
        try:
            self.conn = psycopg2.connect(**self.db_config)
            logger.info("Database connection established")
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise

    def close_db(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")

    def fetch_curriculum_structure(self, grade_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Fetch the complete curriculum structure from database
        Returns list of subtopics with their parent topic and subject info
        """
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)

        query = """
            SELECT
                s.id as subject_id,
                s.name as subject_name,
                t.id as topic_id,
                t.name as topic_name,
                st.id as subtopic_id,
                st.name as subtopic_name,
                g.id as grade_id,
                g.name as grade_name,
                g.level as grade_level,
                t.prerequisite_topic_ids
            FROM subtopics st
            JOIN topics t ON st.topic_id = t.id
            JOIN subjects s ON t.subject_id = s.id
            JOIN grades g ON s.grade_id = g.id
            WHERE st.is_active = true AND t.is_active = true AND s.is_active = true
        """

        params = []
        if grade_id:
            query += " AND g.id = %s"
            params.append(grade_id)

        query += " ORDER BY g.level, s.name, t.name, st.name"

        cursor.execute(query, params)
        results = cursor.fetchall()
        cursor.close()

        logger.info(f"Fetched {len(results)} subtopics from database")
        return [dict(row) for row in results]

    def create_canonical_form(self, question_text: str) -> str:
        """
        Create normalized canonical form for text-based deduplication
        """
        # Convert to lowercase
        text = question_text.lower()
        # Remove punctuation except essential math symbols
        text = re.sub(r'[^\w\s+\-*/=<>()]', '', text)
        # Remove extra whitespace
        text = ' '.join(text.split())
        # Remove common filler words
        filler_words = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'what', 'which', 'how'}
        words = text.split()
        text = ' '.join([w for w in words if w not in filler_words])
        return text

    def create_problem_signature(self, question_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create semantic signature for structural deduplication
        """
        # Extract key structural elements
        signature = {
            'type': question_data.get('question_type'),
            'difficulty': question_data.get('difficulty_level'),
            'concept_hash': hashlib.md5(
                self.create_canonical_form(question_data.get('question_text', '')).encode()
            ).hexdigest()[:12],
            'bloom_level': question_data.get('bloom_taxonomy_level'),
            'num_options': len(question_data.get('options', {}))
        }
        return signature

    def is_duplicate(self, question_data: Dict[str, Any]) -> bool:
        """
        Check if question is a duplicate using both canonical form and problem signature
        """
        canonical = self.create_canonical_form(question_data['question_text'])
        signature_str = json.dumps(
            self.create_problem_signature(question_data),
            sort_keys=True
        )

        # Check canonical form for exact duplicates
        if canonical in self.canonical_forms_set:
            return True

        # Check problem signature for structural duplicates
        if signature_str in self.problem_signatures_set:
            return True

        return False

    def register_question(self, question_data: Dict[str, Any]):
        """
        Register question in deduplication tracking
        """
        canonical = self.create_canonical_form(question_data['question_text'])
        signature_str = json.dumps(
            self.create_problem_signature(question_data),
            sort_keys=True
        )

        self.canonical_forms_set.add(canonical)
        self.problem_signatures_set.add(signature_str)

    def generate_question_with_llm(
        self,
        subtopic_data: Dict[str, Any],
        difficulty: int,
        attempt: int = 1
    ) -> Optional[Dict[str, Any]]:
        """
        Generate a single question using Perplexity Pro API
        Leverages web search for accurate, source-backed content
        """
        prompt = f"""You are an expert educational content creator. Generate a high-quality assessment question for students with ACCURATE, CURRENT information from reliable sources.

Subject: {subtopic_data['subject_name']}
Topic: {subtopic_data['topic_name']}
Subtopic: {subtopic_data['subtopic_name']}
Grade: {subtopic_data['grade_name']} (Level {subtopic_data['grade_level']})
Difficulty Level: {difficulty} (on scale of 1-5, where 1=basic recall, 5=advanced application/synthesis)

IMPORTANT: Search for current, accurate information from educational sources, textbooks, curriculum standards, and academic resources to ensure the question content is factually correct and aligned with current educational standards.

Generate a UNIQUE question (attempt #{attempt}) that:
- Is factually accurate based on current educational standards
- Tests this specific subtopic at the specified difficulty level
- Is appropriate for the grade level
- Is different from previously generated questions
- Uses information from reliable educational sources

Return ONLY a valid JSON object with this exact structure (no markdown, no extra text):
{{
    "question_text": "The complete question text",
    "question_type": "multiple_choice",
    "options": {{
        "A": "First option",
        "B": "Second option",
        "C": "Third option",
        "D": "Fourth option"
    }},
    "correct_answer": "A",
    "bloom_taxonomy_level": "Remember|Understand|Apply|Analyze|Evaluate|Create",
    "estimated_time_seconds": 60,
    "learning_objectives": [
        "Specific learning objective 1",
        "Specific learning objective 2"
    ],
    "explanation": "Detailed explanation of why the correct answer is right and why others are wrong, citing sources when relevant",
    "hints": {{
        "hint1": "First progressive hint",
        "hint2": "Second more specific hint",
        "hint3": "Third hint that strongly guides to answer"
    }},
    "meta_tags": {{
        "cognitive_level": "factual|conceptual|procedural|metacognitive",
        "question_format": "direct|scenario|problem_solving",
        "real_world_application": true
    }},
    "sources_used": [
        "Brief description of sources consulted to verify accuracy"
    ]
}}

Difficulty level guidance:
- Level 1: Basic recall, definitions, simple identification
- Level 2: Understanding, explaining, simple application
- Level 3: Application in new contexts, analysis of relationships
- Level 4: Analysis, comparison, evaluation of complex scenarios
- Level 5: Synthesis, creation, solving novel problems, advanced critical thinking

Bloom's Taxonomy alignment by difficulty:
- Level 1-2: Remember, Understand
- Level 3: Apply, Analyze
- Level 4: Analyze, Evaluate
- Level 5: Evaluate, Create

Ensure the question is UNIQUE, FACTUALLY ACCURATE, and tests a distinct aspect of the subtopic."""

        try:
            # Use Perplexity's sonar model for web-search backed generation
            response = self.client.chat.completions.create(
                model="sonar-pro",  # Perplexity Pro model with search
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert educational content creator who generates accurate, curriculum-aligned assessment questions. Always verify information using reliable educational sources."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=2000,
            )

            response_text = response.choices[0].message.content.strip()

            # Remove markdown code blocks if present
            if response_text.startswith('```'):
                response_text = re.sub(r'^```json?\s*', '', response_text)
                response_text = re.sub(r'\s*```$', '', response_text)

            question_data = json.loads(response_text)

            # Extract citations from Perplexity response if available
            sources = []
            if hasattr(response.choices[0].message, 'citations'):
                citations = response.choices[0].message.citations
                if citations:
                    sources = [
                        {"url": citation, "type": "citation"}
                        for citation in citations
                    ]

            # Add sources from the question content if provided
            if 'sources_used' in question_data:
                for source_desc in question_data['sources_used']:
                    sources.append({
                        "description": source_desc,
                        "type": "reference"
                    })
                del question_data['sources_used']  # Remove from question data

            # Store sources in question data
            question_data['sources'] = sources

            # Validate required fields
            required_fields = [
                'question_text', 'question_type', 'options', 'correct_answer',
                'bloom_taxonomy_level', 'estimated_time_seconds', 'learning_objectives',
                'explanation', 'hints'
            ]

            for field in required_fields:
                if field not in question_data:
                    logger.error(f"Missing required field: {field}")
                    return None

            # Add difficulty level
            question_data['difficulty_level'] = difficulty

            logger.info(f"Generated question with {len(sources)} source(s)")

            return question_data

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Response text: {response_text[:500]}")
            return None
        except Exception as e:
            logger.error(f"Error generating question: {e}")
            return None

    def generate_questions_for_subtopic(
        self,
        subtopic_data: Dict[str, Any],
        questions_per_difficulty: int = 3
    ) -> List[Question]:
        """
        Generate all questions for a single subtopic (3 per difficulty level, 15 total)
        """
        questions = []

        for difficulty in range(1, 6):  # Difficulty levels 1-5
            for q_num in range(questions_per_difficulty):
                max_attempts = 5
                attempt = 1
                generated = False

                while attempt <= max_attempts and not generated:
                    logger.info(
                        f"Generating question for {subtopic_data['subtopic_name']} - "
                        f"Difficulty {difficulty}, Question {q_num + 1}, Attempt {attempt}"
                    )

                    question_data = self.generate_question_with_llm(
                        subtopic_data,
                        difficulty,
                        attempt
                    )

                    if question_data is None:
                        attempt += 1
                        continue

                    # Check for duplicates
                    if self.is_duplicate(question_data):
                        logger.warning(
                            f"Duplicate detected for difficulty {difficulty}, "
                            f"question {q_num + 1}, regenerating..."
                        )
                        attempt += 1
                        continue

                    # Create Question object
                    question = Question(
                        subject_id=subtopic_data['subject_id'],
                        topic_id=subtopic_data['topic_id'],
                        subtopic_id=subtopic_data['subtopic_id'],
                        grade_id=subtopic_data['grade_id'],
                        question_text=question_data['question_text'],
                        question_type=question_data['question_type'],
                        options=question_data['options'],
                        correct_answer=question_data['correct_answer'],
                        difficulty_level=question_data['difficulty_level'],
                        bloom_taxonomy_level=question_data['bloom_taxonomy_level'],
                        estimated_time_seconds=question_data['estimated_time_seconds'],
                        learning_objectives=question_data['learning_objectives'],
                        explanation=question_data['explanation'],
                        hints=question_data['hints'],
                        canonical_form=self.create_canonical_form(question_data['question_text']),
                        problem_signature=self.create_problem_signature(question_data),
                        sources=question_data.get('sources', []),
                        meta_tags=question_data.get('meta_tags', {}),
                        prerequisite_topic_ids=subtopic_data.get('prerequisite_topic_ids', [])
                    )

                    # Register to prevent future duplicates
                    self.register_question(question_data)

                    questions.append(question)
                    generated = True
                    logger.info(f"Successfully generated question {len(questions)}")

                if not generated:
                    logger.error(
                        f"Failed to generate unique question after {max_attempts} attempts "
                        f"for {subtopic_data['subtopic_name']}, difficulty {difficulty}"
                    )

        return questions

    def generate_all_questions(self, grade_id: Optional[str] = None):
        """
        Generate questions for all subtopics (or filtered by grade)
        """
        logger.info("Starting question generation process...")

        # Fetch curriculum structure
        subtopics = self.fetch_curriculum_structure(grade_id)

        if not subtopics:
            logger.warning("No subtopics found in database")
            return

        total_subtopics = len(subtopics)
        logger.info(f"Generating questions for {total_subtopics} subtopics...")

        for idx, subtopic_data in enumerate(subtopics, 1):
            logger.info(
                f"\n{'='*80}\n"
                f"Processing subtopic {idx}/{total_subtopics}: "
                f"{subtopic_data['subject_name']} > {subtopic_data['topic_name']} > "
                f"{subtopic_data['subtopic_name']}\n"
                f"{'='*80}"
            )

            questions = self.generate_questions_for_subtopic(subtopic_data)
            self.question_bank.extend(questions)

            logger.info(
                f"Completed subtopic {idx}/{total_subtopics}. "
                f"Total questions generated: {len(self.question_bank)}"
            )

        logger.info(
            f"\n{'='*80}\n"
            f"Question generation complete!\n"
            f"Total questions generated: {len(self.question_bank)}\n"
            f"{'='*80}"
        )

    def export_to_json(self, output_file: str):
        """
        Export question bank to JSON file
        """
        try:
            questions_dict = [q.to_dict() for q in self.question_bank]

            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(questions_dict, f, indent=2, ensure_ascii=False)

            logger.info(f"Question bank exported to {output_file}")
            logger.info(f"Total questions: {len(questions_dict)}")

            # Generate summary statistics
            self.print_summary()

        except Exception as e:
            logger.error(f"Error exporting to JSON: {e}")
            raise

    def print_summary(self):
        """
        Print summary statistics of generated questions
        """
        if not self.question_bank:
            logger.info("No questions to summarize")
            return

        total = len(self.question_bank)

        # Count by difficulty
        by_difficulty = {}
        for q in self.question_bank:
            by_difficulty[q.difficulty_level] = by_difficulty.get(q.difficulty_level, 0) + 1

        # Count by question type
        by_type = {}
        for q in self.question_bank:
            by_type[q.question_type] = by_type.get(q.question_type, 0) + 1

        # Count by Bloom's taxonomy
        by_bloom = {}
        for q in self.question_bank:
            by_bloom[q.bloom_taxonomy_level] = by_bloom.get(q.bloom_taxonomy_level, 0) + 1

        logger.info("\n" + "="*80)
        logger.info("QUESTION BANK SUMMARY")
        logger.info("="*80)
        logger.info(f"Total Questions: {total}")
        logger.info("\nBy Difficulty Level:")
        for level in sorted(by_difficulty.keys()):
            logger.info(f"  Level {level}: {by_difficulty[level]} questions")

        logger.info("\nBy Question Type:")
        for qtype, count in by_type.items():
            logger.info(f"  {qtype}: {count} questions")

        logger.info("\nBy Bloom's Taxonomy:")
        for bloom, count in sorted(by_bloom.items()):
            logger.info(f"  {bloom}: {count} questions")
        logger.info("="*80 + "\n")


def main():
    """
    Main execution function
    """
    # Database configuration (use environment variables in production)
    db_config = {
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': os.getenv('DB_PORT', '5432'),
        'database': os.getenv('DB_NAME', 'educational_platform'),
        'user': os.getenv('DB_USER', 'postgres'),
        'password': os.getenv('DB_PASSWORD', 'password')
    }

    # Perplexity API key
    perplexity_api_key = os.getenv('PERPLEXITY_API_KEY')
    if not perplexity_api_key:
        logger.error("PERPLEXITY_API_KEY environment variable not set")
        return

    # Optional: Filter by specific grade
    grade_id = os.getenv('GRADE_ID', None)

    # Initialize generator
    generator = QuestionGenerator(db_config, perplexity_api_key)

    try:
        # Connect to database
        generator.connect_db()

        # Generate all questions
        generator.generate_all_questions(grade_id=grade_id)

        # Export to JSON
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        grade_suffix = f"_grade_{grade_id}" if grade_id else "_all_grades"
        output_file = f"question_bank{grade_suffix}_{timestamp}.json"

        generator.export_to_json(output_file)

        logger.info(f"\n✓ Success! Question bank saved to: {output_file}")

    except Exception as e:
        logger.error(f"Error in main execution: {e}")
        raise
    finally:
        generator.close_db()


if __name__ == "__main__":
    main()
