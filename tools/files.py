# tools/files.py
# ============================================
# FILE TOOL — Safely manages files
# ============================================
#
# HOW IT WORKS:
# - All files live in ~/agent-workspace/ ONLY
# - The agent CANNOT touch anything outside this folder
# - This prevents it from accidentally deleting important stuff
# - Think of it as a sandboxed folder for the agent
#
# ============================================

import os
import shutil
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ============================================
# SAFE WORKSPACE — Agent can ONLY touch this folder
# ============================================
SAFE_WORKSPACE = Path.home() / "agent-workspace"
SAFE_WORKSPACE.mkdir(exist_ok=True)  # Create if doesn't exist

print(f"📁 Agent workspace: {SAFE_WORKSPACE}")


def safe_path(filename: str) -> Path:
    """
    SECURITY: Makes sure the path stays inside agent-workspace.

    This prevents "path traversal attacks" like:
    - "../../etc/passwd"  ← would try to read system files
    - "../.env"           ← would try to read your secrets

    Always call this before touching any file.
    """
    # Resolve the full absolute path
    resolved = (SAFE_WORKSPACE / filename).resolve()

    # Make sure it's inside our workspace
    if not str(resolved).startswith(str(SAFE_WORKSPACE.resolve())):
        raise PermissionError(
            f"🚫 Security: Cannot access '{filename}' — "
            f"files must be inside {SAFE_WORKSPACE}"
        )

    return resolved


def list_files(folder: str = ".", **kwargs) -> dict:
    """
    Lists all files in the workspace.

    Args:
        folder: Subfolder to list (default: root of workspace)

    Returns:
        List of filenames
    """
    try:
        path = safe_path(folder)

        if not path.exists():
            return {"files": [], "message": f"Folder '{folder}' doesn't exist"}

        files = []
        for item in path.iterdir():
            files.append({
                "name": item.name,
                "type": "folder" if item.is_dir() else "file",
                "size": f"{item.stat().st_size} bytes" if item.is_file() else "-"
            })

        # Sort: folders first, then files
        files.sort(key=lambda x: (x["type"] == "file", x["name"]))

        return {
            "files": files,
            "count": len(files),
            "workspace": str(SAFE_WORKSPACE)
        }

    except Exception as e:
        return {"error": str(e)}


def read_file(filename: str, **kwargs) -> dict:
    """
    Reads the contents of a file.

    Args:
        filename: Name of file to read

    Returns:
        File contents as text
    """
    try:
        path = safe_path(filename)

        if not path.exists():
            return {"error": f"File '{filename}' not found"}

        if not path.is_file():
            return {"error": f"'{filename}' is a folder, not a file"}

        # Check file isn't too large (10MB limit)
        if path.stat().st_size > 10 * 1024 * 1024:
            return {"error": "File is too large to read (>10MB)"}

        content = path.read_text(encoding='utf-8', errors='replace')
        return {
            "filename": filename,
            "content": content,
            "size": f"{path.stat().st_size} bytes"
        }

    except Exception as e:
        return {"error": str(e)}


def create_file(filename: str, content: str, **kwargs) -> dict:
    """
    Creates a new file with content.

    Args:
        filename: Name of file to create
        content: Text content to write

    Returns:
        Confirmation message
    """
    try:
        path = safe_path(filename)

        # Create parent directories if needed
        path.parent.mkdir(parents=True, exist_ok=True)

        # Write the file
        path.write_text(content, encoding='utf-8')

        return {
            "status": "created",
            "filename": filename,
            "size": f"{path.stat().st_size} bytes",
            "location": str(path)
        }

    except Exception as e:
        return {"error": str(e)}


def delete_file(filename: str, **kwargs) -> dict:
    """
    Deletes a file permanently.
    ⚠️ This is a HIGH RISK action — agent will ask for confirmation first.

    Args:
        filename: Name of file to delete

    Returns:
        Confirmation message
    """
    try:
        path = safe_path(filename)

        if not path.exists():
            return {"error": f"File '{filename}' not found"}

        if path.is_dir():
            shutil.rmtree(path)
            return {"status": "deleted", "type": "folder", "name": filename}
        else:
            path.unlink()
            return {"status": "deleted", "type": "file", "name": filename}

    except Exception as e:
        return {"error": str(e)}


def move_file(src: str, dst: str, **kwargs) -> dict:
    """
    Moves or renames a file.
    ⚠️ This is a HIGH RISK action — agent will ask for confirmation first.

    Args:
        src: Source filename
        dst: Destination filename

    Returns:
        Confirmation message
    """
    try:
        src_path = safe_path(src)
        dst_path = safe_path(dst)

        if not src_path.exists():
            return {"error": f"Source file '{src}' not found"}

        # Create destination directory if needed
        dst_path.parent.mkdir(parents=True, exist_ok=True)

        shutil.move(str(src_path), str(dst_path))
        return {
            "status": "moved",
            "from": src,
            "to": dst
        }

    except Exception as e:
        return {"error": str(e)}


def search_files(query: str, **kwargs) -> dict:
    """
    Searches for files by name.

    Args:
        query: Search term

    Returns:
        List of matching files
    """
    try:
        matches = []
        query_lower = query.lower()

        for item in SAFE_WORKSPACE.rglob("*"):
            if query_lower in item.name.lower():
                matches.append({
                    "name": item.name,
                    "path": str(item.relative_to(SAFE_WORKSPACE)),
                    "type": "folder" if item.is_dir() else "file"
                })

        return {
            "query": query,
            "matches": matches,
            "count": len(matches)
        }

    except Exception as e:
        return {"error": str(e)}


# ============================================
# QUICK TEST
# ============================================
if __name__ == "__main__":
    print("Testing file tools...\n")

    # Create a test file
    result = create_file("test.txt", "Hello from the agent!")
    print(f"Created: {result}")

    # List files
    result = list_files()
    print(f"Files: {[f['name'] for f in result.get('files', [])]}")

    # Read the file
    result = read_file("test.txt")
    print(f"Content: {result.get('content')}")

    # Search
    result = search_files("test")
    print(f"Search results: {result.get('count')} found")

    print(f"\n✅ File tools working! Workspace: {SAFE_WORKSPACE}")
