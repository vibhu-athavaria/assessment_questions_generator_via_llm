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

    def __post_init__(self):
        if self.meta_tags is None:
            self.meta_tags = {}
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
            'meta_tags': self.meta_tags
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

    def fetch_curriculum_structure( self, curriculum_id: str, grade_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Fetch curriculum hierarchy grouped as:

        grade -> subject -> topic -> subtopics[]

        Pivoted from curriculum_topics to ensure proper
        curriculum + grade isolation.
        """

        cursor = self.conn.cursor(cursor_factory=RealDictCursor)

        query = """
            SELECT
                g.id AS grade_id,
                g.name AS grade_name,
                g.level AS grade_level,

                s.id AS subject_id,
                s.code AS subject_code,
                s.name AS subject_name,

                t.id AS topic_id,
                t.name AS topic_name,
                t.canonical_code AS topic_code,

                ct.id AS curriculum_topic_id,
                ct.sequence_order AS topic_sequence,

                st.id AS subtopic_id,
                st.name AS subtopic_name,
                st.canonical_code AS subtopic_code,
                st.sequence_order AS subtopic_sequence

            FROM curriculum_topics ct

            JOIN grades g
                ON ct.grade_id = g.id

            JOIN subjects s
                ON ct.subject_id = s.id

            JOIN topics t
                ON ct.topic_id = t.id

            LEFT JOIN subtopics st
                ON st.curriculum_topic_id = ct.id

            WHERE ct.curriculum_id = %s
            AND ct.is_active = true
            AND t.is_active = true
            AND s.is_active = true
            AND (st.is_active = true OR st.id IS NULL)
        """

        params = [curriculum_id]

        if grade_id:
            query += " AND g.id = %s"
            params.append(grade_id)

        query += """
            ORDER BY
                g.level,
                s.name,
                ct.sequence_order,
                st.sequence_order
        """

        cursor.execute(query, params)
        rows = cursor.fetchall()
        cursor.close()

        logger.info(f"Fetched {len(rows)} curriculum rows")

        if not rows:
            return {}

        structure: Dict[str, Any] = {}

        for row in rows:
            g_id = str(row["grade_id"])
            s_id = str(row["subject_id"])
            t_id = str(row["topic_id"])

            # ----------------------
            # Grade Level
            # ----------------------
            if g_id not in structure:
                structure[g_id] = {
                    "id": g_id,
                    "name": row["grade_name"],
                    "level": row["grade_level"],
                    "subjects": {}
                }

            grade_obj = structure[g_id]

            # ----------------------
            # Subject Level
            # ----------------------
            if s_id not in grade_obj["subjects"]:
                grade_obj["subjects"][s_id] = {
                    "id": s_id,
                    "code": row["subject_code"],
                    "name": row["subject_name"],
                    "topics": {}
                }

            subject_obj = grade_obj["subjects"][s_id]

            # ----------------------
            # Topic Level
            # ----------------------
            if t_id not in subject_obj["topics"]:
                subject_obj["topics"][t_id] = {
                    "id": t_id,
                    "name": row["topic_name"],
                    "canonical_code": row["topic_code"],
                    "sequence_order": row["topic_sequence"],
                    "subtopics": []
                }

            topic_obj = subject_obj["topics"][t_id]

            # ----------------------
            # Subtopic Level
            # ----------------------
            if row["subtopic_id"]:
                topic_obj["subtopics"].append({
                    "id": str(row["subtopic_id"]),
                    "name": row["subtopic_name"],
                    "canonical_code": row["subtopic_code"],
                    "sequence_order": row["subtopic_sequence"]
                })

        logger.info("Curriculum hierarchy constructed successfully")

        return structure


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

    def generate_questions_batch_with_llm(
        self,
        subtopic_context: Dict[str, Any],
        questions_per_difficulty: int = 3,
        difficulty_levels: int = 5
    ) -> Optional[Dict[str, Any]]:
        """
        Generate questions for ALL subtopics under a topic
        in a single Perplexity Pro API call.

        Expected:
            For EACH subtopic:
                questions_per_difficulty * difficulty_levels questions

        Returns structured JSON grouped by subtopic.
        """
        grade_id = subtopic_context["grade_id"]
        grade_name = subtopic_context["grade_name"]
        grade_level = subtopic_context["grade_level"]
        subject_name = subtopic_context["subject_name"]
        subject_id = subtopic_context["subject_id"]
        topic_name = subtopic_context["topic_name"]
        topic_id = subtopic_context["topic_id"]
        subtopic_id = subtopic_context["subtopic_id"]
        subtopic_name = subtopic_context["subtopic_name"]

        prompt = f"""You are an expert educational content creator. Generate a batch of high-quality assessment questions for students with ACCURATE, CURRENT information.

            GRADE: {grade_name} (Level {grade_level})
            SUBJECT: {subject_name}
            TOPIC: {topic_name}
            SUBTOPIC: {subtopic_name}

            For this subtopic:
            - Generate EXACTLY {questions_per_difficulty} questions per difficulty level from 1 to {difficulty_levels}
            - Total = {questions_per_difficulty * difficulty_levels} questions

            IMPORTANT: Generate UNIQUE questions that:
            - Are factually accurate based on current educational standards and reliable sources
            - Test this specific subtopic at the specified difficulty level
            - Are appropriate for the grade level
            - Are different from previously generated questions
            - All options should be qualitatively different, equally plausible and unique

            Return ONLY a valid JSON object with this exact structure (no markdown, no extra text):
            {{
            "questions": [
                {{
                    "subtopic": "{subtopic_name}",
                    "subtopic_id": "{subtopic_id}",
                    "difficulty_level": 1,
                    "question_text": "The complete question text",
                    "question_type": "multiple_choice",
                    "options": {{"A": "First option", "B": "Second option", "C": "Third option", "D": "Fourth option"}},
                    "correct_answer": "A",
                    "bloom_taxonomy_level": "Remember|Understand|Apply|Analyze|Evaluate|Create",
                    "estimated_time_seconds": 60,
                    "learning_objectives": ["Specific learning objective 1", "Specific learning objective 2"],
                    "explanation": "Detailed explanation...",
                    "hints": {{"hint1": "First hint", "hint2": "Second hint", "hint3": "Third hint"}},
                    "meta_tags": {{"cognitive_level": "factual|conceptual|procedural|metacognitive", "question_format": "direct|scenario|problem_solving", "real_world_application": true}},
                    "sources_used": ["Brief description of sources"]
                }}
            ]
            }}

            Difficulty level guidance:
            - Level 1: Basic recall, definitions, simple identification
            - Level 2: Understanding, explaining, simple application
            - Level 3: Application in new contexts, analysis of relationships
            - Level 4: Analysis, comparison, evaluation of complex scenarios
            - Level 5: Synthesis, creation, solving novel problems

            Bloom's Taxonomy alignment by difficulty:
            - Level 1-2: Remember, Understand
            - Level 3: Apply, Analyze
            - Level 4: Analyze, Evaluate
            - Level 5: Evaluate, Create

            Ensure each question is UNIQUE, FACTUALLY ACCURATE, and tests a distinct aspect of the subtopic."""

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
                max_tokens=8000,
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

            # Validate structure
            llm_questions = question_data.get('questions', [])
            if not llm_questions:
                logger.error("No questions in response")
                return []

            questions_list: List[Question] = []

            for qdata in llm_questions:
                # Validate required fields
                required = ['question_text', 'question_type', 'options', 'correct_answer',
                           'bloom_taxonomy_level', 'estimated_time_seconds', 'learning_objectives',
                           'explanation', 'hints']
                if any(field not in qdata for field in required):
                    logger.warning(f"Skipping malformed question: missing fields")
                    continue

                if self.isduplicate(qdata):
                    logger.warning("Duplicate detected, skipping")
                    continue

                # Create Question object
                question = Question(
                    subject_id=subject_id,
                    topic_id=topic_id,
                    subtopic_id=subtopic_id,
                    grade_id=grade_id,
                    question_text=qdata["question_text"],
                    question_type=qdata["question_type"],
                    options=qdata["options"],
                    correct_answer=qdata["correct_answer"],
                    difficulty_level=qdata["difficulty_level"],
                    bloom_taxonomy_level=qdata["bloom_taxonomy_level"],
                    estimated_time_seconds=qdata["estimated_time_seconds"],
                    learning_objectives=qdata["learning_objectives"],
                    explanation=qdata["explanation"],
                    hints=qdata["hints"],
                    canonical_form=self.create_canonical_form(
                        qdata["question_text"]
                    ),
                    problem_signature=self.create_problem_signature(
                        qdata
                    ),
                    sources=qdata.get("sources", []),
                    meta_tags=qdata.get("meta_tags", {})
                )
                self.registerquestion(qdata)
                questions_list.append(question)

            logger.info(f"Generated {len(questions_list)} questions for subtopic '{subtopic_name}'")
            return questions_list

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Response text: {response_text[:500]}")
            return []
        except Exception as e:
            logger.error(f"Error generating questions for subtopic {subtopic_name}: {e}")
            return []

    def generate_questions_for_subtopic(
        self,
        subtopic_context: Dict[str, Any],
        questions_per_difficulty: int = 3,
        difficulty_levels: int = 5
    ) -> List[Question]:
        """
        Generate questions for a subtopic for all difficulty level in a single LLM call.

        Expected output:
            X questions per difficulty level
            Y difficulty levels
            For EACH subtopic

        Total per subtopic = X * Y
        """
        subtopic_name = subtopic_context["subtopic_name"]

        logger.info(
            f"Batch generating questions for a subtopic '{subtopic_name}' "
        )

        # Single LLM call for all difficulty levels
        return self.generate_questions_batch_with_llm(
            subtopic_context=subtopic_context,
            questions_per_difficulty=questions_per_difficulty,
            difficulty_levels=difficulty_levels
        )

    def generate_all_questions(self, curriculum_id: str, grade_id: Optional[str] = None):
        """
        Generate questions grouped by:
        Grade → Subject → Topic

        Question generation now operates per topic,
        batching all subtopics together in a single LLM call.
        """

        logger.info("Starting hierarchical question generation process...")

        curriculum = self.fetch_curriculum_structure(
            curriculum_id=curriculum_id,
            grade_id=grade_id
        )

        if not curriculum:
            logger.warning("No curriculum structure found in database")
            return

        total_generated = 0

        for g_id, grade in curriculum.items():

            logger.info(
                f"\n{'='*80}\n"
                f"Processing Grade: {grade['name']} (Level {grade['level']})\n"
                f"{'='*80}"
            )

            for s_id, subject in grade["subjects"].items():

                for t_id, topic in subject["topics"].items():

                    for st_id, subtopic in topic["subtopics"].items():


                        logger.info(
                            f"\nGenerating for: "
                            f"{grade['name']} > "
                            f"{subject['name']} > "
                            f"{topic['name']} >"
                            f"{subtopic['name']}"
                        )

                        suptopic_context = {
                            "grade_id": g_id,
                            "grade_name": grade["name"],
                            "grade_level": grade["level"],
                            "subject_id": s_id,
                            "subject_name": subject["name"],
                            "topic_id": t_id,
                            "topic_name": topic["name"],
                            "subtopic_id": st_id,
                            "subtopic_name": subtopic["name"]
                        }

                        questions = self.generate_questions_for_subtopic(
                            suptopic_context
                        )

                        self.question_bank.extend(questions)
                        total_generated += len(questions)

                        logger.info(
                            f"Generated {len(questions)} questions for "
                            f"{topic['name']} - {subtopic['name']}. "
                            f"Running total: {total_generated}"
                        )

        logger.info(
            f"\n{'='*80}\n"
            f"Question generation complete!\n"
            f"Total questions generated: {total_generated}\n"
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

    curriculum_id = os.getenv('CURRICULUM_ID')
    if not curriculum_id:
        logger.error("CURRICULUM_ID environment variable not set")
        return

    # Optional: Filter by specific grade
    grade_id = os.getenv('GRADE_ID', None)

    # Initialize generator
    generator = QuestionGenerator(db_config, perplexity_api_key)

    try:
        # Connect to database
        generator.connect_db()

        # Generate all questions
        generator.generate_all_questions(curriculum_id, grade_id=grade_id)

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
