import os
import sys
import subprocess
import time
from seed_memory import seed

def main():
    print("=== GUILD DEMO LAUNCHER ===")
    
    from seed_memory import seed, clear_db
    # Ask to seed, clear, or keep memory
    ans = input("Do you want to (s)eed historical weaknesses, (c)lear memory database, or (k)eep current? (s/c/k) [default: keep]: ").strip().lower()
    if ans == 's':
        seed()
        print("")
    elif ans == 'c':
        clear_db()
        print("")
        
    # Force fast mode for the demo
    os.environ["DEMO_MODE"] = "fast"
    
    # Launch dashboard in background
    print("Launching Streamlit dashboard in the background...")
    dashboard_proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "ui/dashboard.py"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    
    print("\nDashboard is starting! You can view the live feed in your browser (usually http://localhost:8501).")
    print("Starting Guild Orchestrator...\n")
    
    time.sleep(2) # Give streamlit a moment to boot
    
    # Run main.py in foreground to accept input
    try:
        subprocess.run([sys.executable, "main.py"])
    except KeyboardInterrupt:
        print("\nStopping demo...")
    finally:
        print("Terminating dashboard process...")
        dashboard_proc.terminate()
        dashboard_proc.wait()
        print("Goodbye!")

if __name__ == "__main__":
    main()
