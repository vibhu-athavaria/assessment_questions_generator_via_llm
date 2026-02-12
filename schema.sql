-- Educational Platform Database Schema
-- This schema supports the question generation system

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Grades Table
CREATE TABLE IF NOT EXISTS grades (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(50) NOT NULL,
    level INTEGER NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(level)
);

-- Subjects Table
CREATE TABLE IF NOT EXISTS subjects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    grade_id UUID NOT NULL REFERENCES grades(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    code VARCHAR(20),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(grade_id, code)
);

-- Topics Table
CREATE TABLE IF NOT EXISTS topics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    subject_id UUID NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    sequence_order INTEGER,
    prerequisite_topic_ids UUID[] DEFAULT '{}',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Subtopics Table
CREATE TABLE IF NOT EXISTS subtopics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    topic_id UUID NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    sequence_order INTEGER,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Questions Table
CREATE TABLE IF NOT EXISTS questions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    subject_id UUID NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    topic_id UUID NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    subtopic_id UUID NOT NULL REFERENCES subtopics(id) ON DELETE CASCADE,
    grade_id UUID NOT NULL REFERENCES grades(id) ON DELETE CASCADE,
    
    -- Core question fields
    question_text TEXT NOT NULL,
    question_type VARCHAR(50) NOT NULL,
    options JSONB NOT NULL DEFAULT '{}',
    correct_answer TEXT NOT NULL,
    
    -- Metadata
    difficulty_level INTEGER NOT NULL CHECK (difficulty_level BETWEEN 1 AND 5),
    bloom_taxonomy_level VARCHAR(50) NOT NULL,
    estimated_time_seconds INTEGER NOT NULL,
    
    -- Educational content
    learning_objectives TEXT[] NOT NULL DEFAULT '{}',
    explanation TEXT NOT NULL,
    hints JSONB NOT NULL DEFAULT '{}',
    
    -- Sources and citations (from Perplexity)
    sources JSONB DEFAULT '[]',
    
    -- Deduplication
    canonical_form TEXT NOT NULL,
    problem_signature JSONB NOT NULL DEFAULT '{}',
    
    -- Status and tags
    is_active BOOLEAN DEFAULT true,
    meta_tags JSONB DEFAULT '{}',
    prerequisite_topic_ids UUID[] DEFAULT '{}',
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Ensure uniqueness
    UNIQUE(canonical_form, subtopic_id, difficulty_level)
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_questions_subject ON questions(subject_id);
CREATE INDEX IF NOT EXISTS idx_questions_topic ON questions(topic_id);
CREATE INDEX IF NOT EXISTS idx_questions_subtopic ON questions(subtopic_id);
CREATE INDEX IF NOT EXISTS idx_questions_grade ON questions(grade_id);
CREATE INDEX IF NOT EXISTS idx_questions_difficulty ON questions(difficulty_level);
CREATE INDEX IF NOT EXISTS idx_questions_bloom ON questions(bloom_taxonomy_level);
CREATE INDEX IF NOT EXISTS idx_questions_active ON questions(is_active);
CREATE INDEX IF NOT EXISTS idx_questions_canonical ON questions(canonical_form);
CREATE INDEX IF NOT EXISTS idx_questions_signature ON questions USING gin(problem_signature);

-- Updated_at trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply updated_at triggers
CREATE TRIGGER update_grades_updated_at BEFORE UPDATE ON grades
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_subjects_updated_at BEFORE UPDATE ON subjects
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_topics_updated_at BEFORE UPDATE ON topics
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_subtopics_updated_at BEFORE UPDATE ON subtopics
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_questions_updated_at BEFORE UPDATE ON questions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Sample data for testing
INSERT INTO grades (name, level, description) VALUES
    ('Grade 1', 1, 'First grade elementary'),
    ('Grade 2', 2, 'Second grade elementary'),
    ('Grade 3', 3, 'Third grade elementary'),
    ('Grade 4', 4, 'Fourth grade elementary'),
    ('Grade 5', 5, 'Fifth grade elementary'),
    ('Grade 6', 6, 'Sixth grade middle school'),
    ('Grade 7', 7, 'Seventh grade middle school'),
    ('Grade 8', 8, 'Eighth grade middle school'),
    ('Grade 9', 9, 'Ninth grade high school'),
    ('Grade 10', 10, 'Tenth grade high school'),
    ('Grade 11', 11, 'Eleventh grade high school'),
    ('Grade 12', 12, 'Twelfth grade high school')
ON CONFLICT (level) DO NOTHING;

-- Sample subjects (you would add your actual subjects here)
-- Example:
-- INSERT INTO subjects (grade_id, name, code) VALUES
--     ((SELECT id FROM grades WHERE level = 1), 'Mathematics', 'MATH1'),
--     ((SELECT id FROM grades WHERE level = 1), 'English Language Arts', 'ELA1'),
--     ((SELECT id FROM grades WHERE level = 1), 'Science', 'SCI1');
