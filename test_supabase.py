#!/usr/bin/env python3
"""
Test Supabase connection with new API keys
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.database import test_connection, get_table_schema, create_interview_session
import uuid
from datetime import datetime

def main():
    print("🧪 Testing Supabase Connection with New API Keys")
    print("=" * 50)
    
    # Test 1: Basic connection
    print("\n1. Testing basic connection...")
    if test_connection():
        print("   ✅ Basic connection successful!")
    else:
        print("   ❌ Basic connection failed")
        return
    
    # Test 2: Table schema
    print("\n2. Checking table schema...")
    schema = get_table_schema()
    if schema:
        print(f"   ✅ Table check completed")
        if schema.get('columns'):
            print(f"   Columns: {', '.join(schema['columns'])}")
    else:
        print("   ⚠️  Could not get schema (table might not exist)")
    
    # Test 3: Create a test session
    print("\n3. Creating test session...")
    test_session = {
        "session_id": f"test_{uuid.uuid4().hex[:8]}",
        "role": "Software Engineer",
        "experience_level": "Mid",
        "user_name": "Test User",
        "conversation_history": [
            {"role": "assistant", "content": "Hello, let's start the interview."},
            {"role": "user", "content": "I'm ready!"}
        ],
        "current_question": 1,
        "status": "active"
    }
    
    created = create_interview_session(test_session)
    if created:
        print(f"   ✅ Created session: {test_session['session_id']}")
        print(f"   Session ID in DB: {created.get('id')}")
    else:
        print("   ❌ Failed to create session")
        print("   This might be because:")
        print("   - Table doesn't exist (run SQL setup)")
        print("   - Row Level Security (RLS) is blocking")
        print("   - API key doesn't have write permissions")
    
    print("\n" + "=" * 50)
    print("✅ Test completed!")
    
    if not created:
        print("\n📋 Next steps:")
        print("1. Run the SQL to create tables in Supabase")
        print("2. Check RLS policies if using publishable key")
        print("3. Try with a secret key if publishable key fails")

if __name__ == "__main__":
    main()