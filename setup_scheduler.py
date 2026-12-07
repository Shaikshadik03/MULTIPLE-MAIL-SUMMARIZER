import subprocess
import sys
import os

def create_task(task_name: str, hour: int, minute: int, mode: str):
    python_exe = sys.executable
    script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cli_scan.py")

    cmd = [
        "schtasks", "/create",
        "/tn", task_name,
        "/tr", f'"{python_exe}" "{script_path}" --mode {mode}',
        "/sc", "DAILY",
        "/st", f"{hour:02d}:{minute:02d}",
        "/f",
        "/rl", "HIGHEST"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode == 0:
        print(f"[OK] Task '{task_name}' scheduled at {hour:02d}:{minute:02d} daily.")
    else:
        print(f"[Error] Failed to create task '{task_name}':")
        print(result.stderr)

def main():
    print("=" * 65)
    print(">> Setting up Windows Task Scheduler for Daily Briefings...")
    print(f">> Python executable: {sys.executable}")
    print("=" * 65)

    create_task("InboxAI_Morning_Briefing", hour=8, minute=0, mode="morning")
    create_task("InboxAI_Night_Briefing", hour=20, minute=0, mode="night")

    print("\nDone! Briefings will run automatically at 8:00 AM and 8:00 PM daily.")
    print("To test immediately: python cli_scan.py --mode morning")

if __name__ == "__main__":
    main()
