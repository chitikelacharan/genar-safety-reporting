"""
GenAR Application Launcher

Safe multi-platform runner for the GenAR FastAPI Server & Dashboard.
Avoids Windows multiprocessing spawn reloader issues.
"""

import sys
import multiprocessing
from pathlib import Path

# Add backend directory to sys.path
root_dir = Path(__file__).resolve().parent
backend_dir = root_dir / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

if __name__ == "__main__":
    multiprocessing.freeze_support()
    import uvicorn
    print("=" * 60)
    print("  Starting GenAR Regulatory Safety Reporting System")
    print("  Dashboard URL: http://127.0.0.1:8000/")
    print("=" * 60)
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
        app_dir=str(backend_dir),
    )
