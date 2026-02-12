#!/usr/bin/env python3
"""
Master Question Generation Workflow
Orchestrates the complete question generation and validation process
"""

import os
import sys
import subprocess
import argparse
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class WorkflowOrchestrator:
    """Manage the complete question generation workflow"""

    def __init__(self, curriculum_id: str, grade_id=None, skip_validation=False, skip_import=False):
        self.curriculum_id = curriculum_id
        self.grade_id = grade_id
        self.skip_validation = skip_validation
        self.skip_import = skip_import
        self.output_file = None

    def check_environment(self):
        """Verify environment is properly configured"""
        logger.info("Checking environment configuration...")

        required_vars = ['PERPLEXITY_API_KEY', 'DB_NAME', 'DB_USER', 'DB_PASSWORD']
        missing_vars = []

        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)

        if missing_vars:
            logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
            logger.error("Please configure your .env file")
            return False

        logger.info("✓ Environment configured correctly")
        return True

    def check_database_connection(self):
        """Test database connection"""
        logger.info("Testing database connection...")

        try:
            import psycopg2
            conn = psycopg2.connect(
                host=os.getenv('DB_HOST', 'localhost'),
                port=os.getenv('DB_PORT', '5432'),
                database=os.getenv('DB_NAME'),
                user=os.getenv('DB_USER'),
                password=os.getenv('DB_PASSWORD')
            )
            conn.close()
            logger.info("✓ Database connection successful")
            return True
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            return False

    def run_sample_data_generation(self):
        """Generate sample curriculum data"""
        logger.info("\n" + "="*80)
        logger.info("STEP 1: Generate Sample Curriculum Data")
        logger.info("="*80)

        result = subprocess.run(
            ['python', 'generate_sample_data.py'],
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            logger.error("Sample data generation failed")
            logger.error(result.stderr)
            return False

        logger.info(result.stdout)
        logger.info("✓ Sample data generated successfully")
        return True

    def run_question_generation(self):
        """Run the question generator"""
        logger.info("\n" + "="*80)
        logger.info("STEP 2: Generate Questions")
        logger.info("="*80)

        env = os.environ.copy()
        env['CURRICULUM_ID'] = self.curriculum_id

        if self.grade_id:
            env['GRADE_ID'] = self.grade_id
            logger.info(f"Generating questions for grade: {self.grade_id}")
        else:
            logger.info("Generating questions for all grades")

        result = subprocess.run(
            ['python', 'question_generator_batch.py'],
            env=env,
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            logger.error("Question generation failed")
            logger.error(result.stderr)
            return False

        # Extract output filename from the logs
        output = result.stdout
        logger.info(output)

        # Find the output filename
        for line in output.split('\n'):
            if 'question_bank' in line and '.json' in line:
                parts = line.split()
                for part in parts:
                    if part.endswith('.json') and 'question_bank' in part:
                        self.output_file = part
                        break

        if not self.output_file:
            logger.error("Could not determine output filename")
            return False

        logger.info(f"✓ Questions generated: {self.output_file}")
        return True

    def run_validation(self):
        """Validate generated questions"""
        if self.skip_validation:
            logger.info("\nSkipping validation (--skip-validation flag set)")
            return True

        logger.info("\n" + "="*80)
        logger.info("STEP 3: Validate Questions")
        logger.info("="*80)

        if not self.output_file or not os.path.exists(self.output_file):
            logger.error(f"Output file not found: {self.output_file}")
            return False

        result = subprocess.run(
            ['python', 'validate_questions.py', self.output_file],
            capture_output=True,
            text=True
        )

        logger.info(result.stdout)

        if "CRITICAL ISSUES" in result.stdout:
            logger.warning("⚠️  Critical issues found in validation")
            response = input("Continue with import anyway? (y/N): ")
            if response.lower() != 'y':
                logger.info("Stopping workflow. Please fix issues and try again.")
                return False

        logger.info("✓ Validation complete")
        return True

    def run_database_import(self):
        """Import questions to database"""
        if self.skip_import:
            logger.info("\nSkipping database import (--skip-import flag set)")
            return True

        logger.info("\n" + "="*80)
        logger.info("STEP 4: Import to Database")
        logger.info("="*80)

        if not self.output_file or not os.path.exists(self.output_file):
            logger.error(f"Output file not found: {self.output_file}")
            return False

        result = subprocess.run(
            ['python', 'db_insert_questions.py', self.output_file],
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            logger.error("Database import failed")
            logger.error(result.stderr)
            return False

        logger.info(result.stdout)
        logger.info("✓ Questions imported to database")
        return True

    def run_workflow(self, setup_sample_data=False):
        """Execute complete workflow"""
        start_time = datetime.now()

        logger.info("\n" + "="*80)
        logger.info("QUESTION GENERATION WORKFLOW")
        logger.info("="*80)
        logger.info(f"Started at: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*80 + "\n")

        # Pre-flight checks
        if not self.check_environment():
            return False

        if not self.check_database_connection():
            return False

        # Step 1: Sample data (optional)
        if setup_sample_data:
            if not self.run_sample_data_generation():
                return False

        # Step 2: Generate questions
        if not self.run_question_generation():
            return False

        # Step 3: Validate
        if not self.run_validation():
            return False

        # Step 4: Import to database
        if not self.run_database_import():
            return False

        # Success summary
        end_time = datetime.now()
        duration = end_time - start_time

        logger.info("\n" + "="*80)
        logger.info("WORKFLOW COMPLETE!")
        logger.info("="*80)
        logger.info(f"Started:  {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"Finished: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"Duration: {duration}")
        logger.info(f"Output:   {self.output_file}")
        logger.info("="*80 + "\n")

        return True


def main():
    """Main execution with CLI arguments"""
    parser = argparse.ArgumentParser(
        description='Question Generation System - Complete Workflow',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Full workflow with sample data setup
  python run_workflow.py --curriculum-id "550e8400-e29b-41d4-a716-446655440000" --setup-sample-data

  # Generate for specific grade only
  python run_workflow.py --curriculum-id "550e8400-e29b-41d4-a716-446655440000" --grade-id "550e8400-e29b-41d4-a716-446655440000"

  # Generate without validation or import (just create JSON)
  python run_workflow.py --curriculum-id "550e8400-e29b-41d4-a716-446655440000" --skip-validation --skip-import

  # Quick test run
  python run_workflow.py --curriculum-id "550e8400-e29b-41d4-a716-446655440000" --setup-sample-data --skip-import
        """
    )

    parser.add_argument(
        '--curriculum-id',
        type=str,
        help='Generate questions for specific curriculum (UUID)',
        required=True
    )

    parser.add_argument(
        '--grade-id',
        type=str,
        help='Generate questions for specific grade (UUID)'
    )

    parser.add_argument(
        '--setup-sample-data',
        action='store_true',
        help='Generate sample curriculum data before question generation'
    )

    parser.add_argument(
        '--skip-validation',
        action='store_true',
        help='Skip question validation step'
    )

    parser.add_argument(
        '--skip-import',
        action='store_true',
        help='Skip database import step'
    )

    args = parser.parse_args()

    # Create orchestrator
    orchestrator = WorkflowOrchestrator(
        curriculum_id=args.curriculum_id,
        grade_id=args.grade_id,
        skip_validation=args.skip_validation,
        skip_import=args.skip_import
    )

    # Run workflow
    success = orchestrator.run_workflow(setup_sample_data=args.setup_sample_data)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
