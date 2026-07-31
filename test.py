from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv()
sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SECRET_KEY"])


result = sb.auth.sign_in_with_password({"email": "actual@email.com", "password": "actualpassword"})
print(result.session.access_token)