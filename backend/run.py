import os
import sys

# Fix for Windows Anaconda environments missing sqlite3.dll
if os.name == 'nt':
    # Try to deduce the path from sys.executable
    # sys.executable is usually .../python.exe
    base_path = os.path.dirname(sys.executable)
    # The DLLs are often in Library/bin in Anaconda envs
    paths_to_add = [
        os.path.join(base_path, 'Library', 'bin'),
        os.path.join(base_path, 'Library', 'mingw-w64', 'bin'),
        os.path.join(base_path, 'Library', 'usr', 'bin'),
        os.path.join(base_path, 'bin'),
        os.path.join(base_path, 'Scripts'),
        base_path,
        # Fallback to parent Anaconda Library/bin (for broken envs)
        os.path.abspath(os.path.join(base_path, '..', '..', 'Library', 'bin')) 
    ]
    
    for path in paths_to_add:
        if os.path.exists(path):
            os.environ['PATH'] = path + os.pathsep + os.environ['PATH']
            # For Python 3.8+, we need to explicitly add DLL directories
            if hasattr(os, 'add_dll_directory'):
                try:
                    os.add_dll_directory(path)
                except Exception:
                    pass
            print(f"Added {path} to PATH for DLL fix")

from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True, port=5001)
