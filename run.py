"""One command to run the whole site:   python run.py

Installs the requirements (first time only) and starts the server.
Open http://localhost:8000   (seller sign up: /seller/signup, seller login: /seller/login)
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
PORT = os.getenv("PORT", "8000")


def main() -> None:
    try:
        import fastapi, uvicorn, jinja2  # noqa: F401
    except ImportError:
        print("Installing requirements (first run only)...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(BACKEND / "requirements.txt")])
    print(f"\nShop:           http://localhost:{PORT}")
    print(f"Seller sign up: http://localhost:{PORT}/seller/signup")
    print(f"Seller login:   http://localhost:{PORT}/seller/login\n")
    os.chdir(BACKEND)
    os.execv(sys.executable, [sys.executable, "-m", "uvicorn", "app.main:app", "--reload", "--port", PORT])


if __name__ == "__main__":
    main()
