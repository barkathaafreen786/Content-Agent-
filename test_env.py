from dotenv import load_dotenv
import os
load_dotenv()
g = os.environ.get('GOOGLE_API_KEY', '')
q = os.environ.get('GROQ_API_KEY', '')
print(f'GOOGLE_API_KEY  loaded: {bool(g)}  length: {len(g)}')
print(f'GROQ_API_KEY    loaded: {bool(q)}  length: {len(q)}')
