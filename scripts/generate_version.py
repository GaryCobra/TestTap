import subprocess
import os

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "version.py")


def main():
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        capture_output=True, text=True, cwd=os.path.dirname(OUTPUT_DIR)
    ).stdout.strip()

    timestamp = subprocess.run(
        ["git", "log", "-1", "--format=%cd", "--date=iso"],
        capture_output=True, text=True, cwd=os.path.dirname(OUTPUT_DIR)
    ).stdout.strip()

    content = f'''"""Auto-generated version info. DO NOT EDIT."""
CURRENT_COMMIT = "{commit}"
CURRENT_TIMESTAMP = "{timestamp}"
'''

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Generated {OUTPUT_FILE}: commit={commit}")


if __name__ == "__main__":
    main()
