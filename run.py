import subprocess
import sys
import time
import os

def run():
    # Detect active Python environment
    python_exe = sys.executable
    print(f"Active Python interpreter: {python_exe}")
    
    print("Starting FastAPI Backend (Uvicorn) on port 8000...")
    backend_proc = subprocess.Popen([
        python_exe, "-m", "uvicorn", "backend.main:app", 
        "--host", "127.0.0.1", "--port", "8000"
    ])

    # Let the backend start up
    time.sleep(1)

    print("Starting Streamlit Frontend on port 8501...")
    frontend_proc = subprocess.Popen([
        python_exe, "-m", "streamlit", "run", "app.py"
    ])

    try:
        while True:
            # Periodically poll processes status
            backend_rc = backend_proc.poll()
            if backend_rc is not None:
                print(f"Backend process terminated with code {backend_rc}")
                break
            
            frontend_rc = frontend_proc.poll()
            if frontend_rc is not None:
                print(f"Frontend process terminated with code {frontend_rc}")
                break
                
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down backend and frontend processes...")
    finally:
        backend_proc.terminate()
        frontend_proc.terminate()
        backend_proc.wait()
        frontend_proc.wait()
        print("Processes cleaned up successfully.")

if __name__ == "__main__":
    run()
