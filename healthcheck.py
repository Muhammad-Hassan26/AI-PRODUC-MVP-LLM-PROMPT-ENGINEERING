"""Exit 0 if the app answers its health endpoint, 1 otherwise (for Docker)."""
import sys
import urllib.request

try:
    urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=4)
except Exception:
    sys.exit(1)
