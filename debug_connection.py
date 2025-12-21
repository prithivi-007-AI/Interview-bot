# debug_connection.py
import os
# Force a fresh read of the environment
from dotenv import load_dotenv
load_dotenv(override=True)

# === MANUALLY SET YOUR CORRECT CREDENTIALS HERE ===
MANUAL_URL = "https://sqhlckqsnnrjjswrxhrp.supabase.co"  # Your Project URL
MANUAL_KEY = "sb_publishable_D1OqoGZGvx0u-2PSjpvwjA_ITCn8qq1"  # <<< PASTE YOUR NEW SECRET KEY HERE
# ===================================================

print("🧪 Debug: Direct Connection Test")
print("=" * 50)

# Try with manual credentials first
from supabase import create_client
try:
    print("1. Testing with MANUAL credentials...")
    client = create_client(MANUAL_URL, MANUAL_KEY)
    # Try a simple query to see if the table exists
    response = client.table("interview_sessions").select("*", count="exact").limit(1).execute()
    print(f"   ✅ SUCCESS! Table exists. Connection works.")
    print(f"   Count from 'interview_sessions': {response.count}")
except Exception as e:
    print(f"   ❌ FAILED with manual creds: {e}")

print("-" * 50)

# Then try with what's loaded from .env
print("2. Testing with credentials from `.env` file...")
env_url = os.getenv("SUPABASE_URL")
env_key = os.getenv("SUPABASE_KEY")
print(f"   Loaded SUPABASE_URL: {env_url}")
print(f"   Loaded SUPABASE_KEY starts with: {env_key[:20] if env_key else 'NOT FOUND'}...")
print(f"   .env file location: {os.path.abspath('.env')}")

if env_url and env_key:
    try:
        client_env = create_client(env_url, env_key)
        response_env = client_env.table("interview_sessions").select("*", count="exact").limit(1).execute()
        print(f"   ✅ SUCCESS with .env credentials!")
    except Exception as e:
        print(f"   ❌ FAILED with .env creds: {e}")
else:
    print("   ⚠️  SKIPPED: URL or Key from .env is empty.")

print("=" * 50)