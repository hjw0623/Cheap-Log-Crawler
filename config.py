import os
from dotenv import load_dotenv

load_dotenv()

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8080")
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "")

REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "10"))
REQUEST_DELAY = int(os.getenv("REQUEST_DELAY", "2"))
MAX_RETRY = int(os.getenv("MAX_RETRY", "3"))

CIRCUIT_BREAKER_COOLDOWN = int(os.getenv("CIRCUIT_BREAKER_COOLDOWN", "30"))
ID_CACHE_MAX_SIZE = int(os.getenv("ID_CACHE_MAX_SIZE", "200"))

USER_AGENT = os.getenv(
    "USER_AGENT",
    "CheapLog-Bot/1.0 (+https://cheaplog.kr; contact@cheaplog.kr)"
)
