-- Supabase SQL Setup for Interview Practice Partner
-- Run this in your Supabase SQL Editor

-- Create interview_sessions table
CREATE TABLE IF NOT EXISTS interview_sessions (
    id BIGSERIAL PRIMARY KEY,
    session_id TEXT UNIQUE NOT NULL,
    role TEXT NOT NULL,
    experience_level TEXT DEFAULT 'mid',
    user_name TEXT DEFAULT 'Anonymous',
    conversation_history JSONB DEFAULT '[]'::jsonb,
    current_question INTEGER DEFAULT 1,
    feedback JSONB,
    started_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    status TEXT DEFAULT 'active',
    metadata JSONB DEFAULT '{}'::jsonb,
    has_feedback BOOLEAN DEFAULT FALSE,
    feedback_generated_at TIMESTAMPTZ,
    
    -- Indexes for better performance
    CONSTRAINT valid_status CHECK (status IN ('active', 'completed', 'feedback_provided')),
    CONSTRAINT valid_experience CHECK (experience_level IN ('Junior', 'Mid', 'Senior', 'Executive'))
);

-- Create indexes for common queries
CREATE INDEX IF NOT EXISTS idx_sessions_user_name ON interview_sessions(user_name);
CREATE INDEX IF NOT EXISTS idx_sessions_status ON interview_sessions(status);
CREATE INDEX IF NOT EXISTS idx_sessions_started_at ON interview_sessions(started_at DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_role ON interview_sessions(role);
CREATE INDEX IF NOT EXISTS idx_sessions_session_id ON interview_sessions(session_id);

-- Create function to automatically update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger for updated_at
CREATE TRIGGER update_interview_sessions_updated_at
    BEFORE UPDATE ON interview_sessions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Create function to calculate average score per role
CREATE OR REPLACE FUNCTION get_average_score_by_role()
RETURNS TABLE(role TEXT, avg_score NUMERIC, total_sessions BIGINT) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        s.role,
        ROUND(AVG((s.feedback->>'score')::NUMERIC), 2) as avg_score,
        COUNT(*) as total_sessions
    FROM interview_sessions s
    WHERE s.feedback IS NOT NULL 
      AND s.feedback->>'score' IS NOT NULL
    GROUP BY s.role
    ORDER BY avg_score DESC;
END;
$$ LANGUAGE plpgsql;

-- Create view for session analytics
CREATE OR REPLACE VIEW session_analytics AS
SELECT 
    DATE_TRUNC('day', started_at) as interview_date,
    role,
    experience_level,
    COUNT(*) as total_sessions,
    AVG(CASE WHEN feedback->>'score' IS NOT NULL THEN (feedback->>'score')::NUMERIC END) as avg_score,
    AVG(current_question) as avg_questions_answered
FROM interview_sessions
GROUP BY DATE_TRUNC('day', started_at), role, experience_level
ORDER BY interview_date DESC;

-- Enable Row Level Security (RLS)
ALTER TABLE interview_sessions ENABLE ROW LEVEL SECURITY;

-- Create policy for public access (adjust for production)
CREATE POLICY "Allow public access" ON interview_sessions
    FOR ALL USING (true);

-- Insert sample data for testing (optional)
INSERT INTO interview_sessions (session_id, role, experience_level, user_name, status)
VALUES 
    ('sample-123', 'Software Engineer', 'Mid', 'Test User', 'completed'),
    ('sample-456', 'Data Scientist', 'Senior', 'Test User', 'feedback_provided')
ON CONFLICT (session_id) DO NOTHING;

-- Comments for documentation
COMMENT ON TABLE interview_sessions IS 'Stores mock interview sessions for the Interview Practice Partner application';
COMMENT ON COLUMN interview_sessions.conversation_history IS 'JSON array of conversation messages between AI and user';
COMMENT ON COLUMN interview_sessions.feedback IS 'JSON object containing AI-generated feedback for the interview';
COMMENT ON COLUMN interview_sessions.metadata IS 'Additional metadata about the interview session';