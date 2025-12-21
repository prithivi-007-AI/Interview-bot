#!/usr/bin/env python3
"""
Database setup script for Interview Practice Partner
Run this script to create the necessary Supabase tables
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent))

from app.models.database import create_tables, test_connection

def main():
    print("🔧 Setting up Interview Practice Partner Database...")
    
    try:
        # Test connection
        print("Testing Supabase connection...")
        if test_connection():
            print("✅ Connected to Supabase successfully!")
        else:
            print("❌ Failed to connect to Supabase")
            return
        
        # Create tables
        print("\nCreating database tables...")
        success = create_tables()
        
        if success:
            print("""
            ✅ Database setup completed successfully!
            
            Next steps:
            1. Run the backend server:
               uvicorn app.main:app --reload --port 8000
               
            2. Run the frontend:
               streamlit run frontend/streamlit_app.py
               
            3. Open http://localhost:8501 in your browser
            """)
        else:
            print("❌ Database setup failed")
            
    except Exception as e:
        print(f"❌ Error during setup: {str(e)}")
        print("\nPlease ensure:")
        print("1. Your .env file is properly configured")
        print("2. Supabase credentials are correct")
        print("3. You have internet connection")

if __name__ == "__main__":
    main()