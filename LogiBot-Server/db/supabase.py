from supabase import create_client, Client
import os
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("SUPABASE_KEY")
url = os.getenv("SUPABASE_URL")

supabase: Client = create_client(url, key)