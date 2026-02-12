"""
Database Insertion Utility
Batch import generated questions into the database with transaction support
"""

import os
import json
import psycopg2
from psycopg2.extras import execute_values, Json
from typing import List, Dict, Any
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class QuestionImporter:
    """Import questions from JSON into database"""

    def __init__(self, db_config: Dict[str, str]):
        self.db_config = db_config
        self.conn = None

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

    def load_questions_from_json(self, json_file: str) -> List[Dict[str, Any]]:
        """Load questions from JSON file"""
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                questions = json.load(f)
            logger.info(f"Loaded {len(questions)} questions from {json_file}")
            return questions
        except Exception as e:
            logger.error(f"Error loading JSON file: {e}")
            raise

    def insert_questions(self, questions: List[Dict[str, Any]], batch_size: int = 100):
        """
        Insert questions into database in batches with transaction support
        """
        cursor = self.conn.cursor()
        total = len(questions)
        inserted = 0
        failed = 0

        try:
            # Begin transaction
            logger.info(f"Starting batch insertion of {total} questions...")

            insert_query = """
                INSERT INTO questions (
                    subject_id, topic_id, subtopic_id, grade_id,
                    question_text, question_type, options, correct_answer,
                    difficulty_level, bloom_taxonomy_level, estimated_time_seconds,
                    learning_objectives, explanation, hints, sources,
                    canonical_form, problem_signature,
                    is_active, meta_tags, prerequisite_topic_ids,
                    created_at, updated_at
                ) VALUES %s
                ON CONFLICT (canonical_form, subtopic_id, difficulty_level)
                DO NOTHING
            """

            # Process in batches
            for i in range(0, total, batch_size):
                batch = questions[i:i + batch_size]

                # Prepare values for batch insert
                values = []
                for q in batch:
                    values.append((
                        q['subject_id'],
                        q['topic_id'],
                        q['subtopic_id'],
                        q['grade_id'],
                        q['question_text'],
                        q['question_type'],
                        Json(q['options']),
                        q['correct_answer'],
                        q['difficulty_level'],
                        q['bloom_taxonomy_level'],
                        q['estimated_time_seconds'],
                        q['learning_objectives'],
                        q['explanation'],
                        Json(q['hints']),
                        Json(q.get('sources', [])),
                        q['canonical_form'],
                        Json(q['problem_signature']),
                        q['is_active'],
                        Json(q.get('meta_tags', {})),
                        q.get('prerequisite_topic_ids', []),
                        datetime.now(),
                        datetime.now()
                    ))

                try:
                    execute_values(cursor, insert_query, values)
                    batch_inserted = cursor.rowcount
                    inserted += batch_inserted

                    logger.info(
                        f"Batch {i//batch_size + 1}: "
                        f"Inserted {batch_inserted}/{len(batch)} questions "
                        f"(Total: {inserted}/{total})"
                    )
                except Exception as e:
                    logger.error(f"Error in batch {i//batch_size + 1}: {e}")
                    failed += len(batch)
                    # Continue with next batch

            # Commit transaction
            self.conn.commit()
            logger.info(
                f"\nInsertion complete!\n"
                f"Successfully inserted: {inserted}\n"
                f"Failed: {failed}\n"
                f"Total processed: {total}"
            )

        except Exception as e:
            self.conn.rollback()
            logger.error(f"Transaction rolled back due to error: {e}")
            raise
        finally:
            cursor.close()

    def validate_questions(self, questions: List[Dict[str, Any]]) -> tuple[List[Dict], List[Dict]]:
        """
        Validate questions before insertion
        Returns: (valid_questions, invalid_questions)
        """
        valid = []
        invalid = []

        required_fields = [
            'subject_id', 'topic_id', 'subtopic_id', 'grade_id',
            'question_text', 'question_type', 'options', 'correct_answer',
            'difficulty_level', 'bloom_taxonomy_level', 'estimated_time_seconds',
            'learning_objectives', 'explanation', 'hints',
            'canonical_form', 'problem_signature'
        ]

        for idx, q in enumerate(questions):
            missing_fields = [field for field in required_fields if field not in q]

            if missing_fields:
                logger.warning(
                    f"Question {idx + 1} missing fields: {missing_fields}"
                )
                invalid.append(q)
            else:
                valid.append(q)

        logger.info(
            f"Validation complete: {len(valid)} valid, {len(invalid)} invalid questions"
        )
        return valid, invalid

    def get_insertion_stats(self) -> Dict[str, Any]:
        """
        Get statistics on inserted questions
        """
        cursor = self.conn.cursor()

        stats = {}

        # Total questions
        cursor.execute("SELECT COUNT(*) FROM questions")
        stats['total_questions'] = cursor.fetchone()[0]

        # By difficulty
        cursor.execute("""
            SELECT difficulty_level, COUNT(*)
            FROM questions
            GROUP BY difficulty_level
            ORDER BY difficulty_level
        """)
        stats['by_difficulty'] = dict(cursor.fetchall())

        # By grade
        cursor.execute("""
            SELECT g.name, COUNT(*)
            FROM questions q
            JOIN grades g ON q.grade_id = g.id
            GROUP BY g.name
            ORDER BY g.level
        """)
        stats['by_grade'] = dict(cursor.fetchall())

        # By subject
        cursor.execute("""
            SELECT s.name, COUNT(*)
            FROM questions q
            JOIN subjects s ON q.subject_id = s.id
            GROUP BY s.name
            ORDER BY s.name
        """)
        stats['by_subject'] = dict(cursor.fetchall())

        cursor.close()
        return stats


def main():
    """Main execution function"""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python db_insert_questions.py <json_file>")
        print("Example: python db_insert_questions.py question_bank_all_grades_20250212.json")
        sys.exit(1)

    json_file = sys.argv[1]

    if not os.path.exists(json_file):
        logger.error(f"File not found: {json_file}")
        sys.exit(1)

    # Database configuration
    db_config = {
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': os.getenv('DB_PORT', '5432'),
        'database': os.getenv('DB_NAME', 'educational_platform'),
        'user': os.getenv('DB_USER', 'postgres'),
        'password': os.getenv('DB_PASSWORD', 'password')
    }

    importer = QuestionImporter(db_config)

    try:
        # Connect to database
        importer.connect_db()

        # Load questions
        questions = importer.load_questions_from_json(json_file)

        # Validate questions
        valid_questions, invalid_questions = importer.validate_questions(questions)

        if invalid_questions:
            logger.warning(
                f"Found {len(invalid_questions)} invalid questions. "
                f"These will be skipped."
            )

        if not valid_questions:
            logger.error("No valid questions to insert!")
            sys.exit(1)

        # Insert valid questions
        importer.insert_questions(valid_questions)

        # Print statistics
        stats = importer.get_insertion_stats()

        logger.info("\n" + "="*80)
        logger.info("DATABASE STATISTICS")
        logger.info("="*80)
        logger.info(f"Total questions in database: {stats['total_questions']}")

        logger.info("\nBy Difficulty:")
        for level, count in sorted(stats['by_difficulty'].items()):
            logger.info(f"  Level {level}: {count}")

        logger.info("\nBy Grade:")
        for grade, count in stats['by_grade'].items():
            logger.info(f"  {grade}: {count}")

        logger.info("\nBy Subject:")
        for subject, count in stats['by_subject'].items():
            logger.info(f"  {subject}: {count}")

        logger.info("="*80)

    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)
    finally:
        importer.close_db()


if __name__ == "__main__":
    main()
