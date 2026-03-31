import os
from dotenv import load_dotenv

load_dotenv()

TRUECOACH_EMAIL = os.environ["TRUECOACH_EMAIL"]
TRUECOACH_PASSWORD = os.environ["TRUECOACH_PASSWORD"]
# Optional — discovered at runtime if not set

API_BASE = "https://app.truecoach.co/proxy/api"
OUTPUT_DIR = "output"
