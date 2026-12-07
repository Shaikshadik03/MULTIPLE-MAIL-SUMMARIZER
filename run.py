import uvicorn
import os
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    print("=" * 65)
    print(">> INBOX AGENT: AI Executive Assistant & Opportunity Engine")
    print(">> Web Dashboard: http://localhost:8000")
    print(">> API Docs:      http://localhost:8000/docs")
    print("=" * 65)
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
