import os
import subprocess
import sys

def build():
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onefile",
        "--name", "PrintDrop",
        "--add-data", f"app/templates{os.pathsep}app/templates",
        "--hidden-import", "uvicorn.logging",
        "--hidden-import", "uvicorn.loops",
        "--hidden-import", "uvicorn.loops.auto",
        "--hidden-import", "uvicorn.protocols",
        "--hidden-import", "uvicorn.protocols.http",
        "--hidden-import", "uvicorn.protocols.http.auto",
        "--hidden-import", "uvicorn.lifespan",
        "--hidden-import", "uvicorn.lifespan.on",
        "run_printdrop.py"
    ]
    print("Building PrintDrop executable...")
    subprocess.run(cmd, check=True)
    print("Done! Find your executable in dist/PrintDrop.exe")

if __name__ == "__main__":
    build()
