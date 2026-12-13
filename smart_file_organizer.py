import os
import shutil
import hashlib
from pathlib import Path
from datetime import datetime


# ============================================================
# SMART FILE ORGANIZER
# ============================================================

VERSION = "1.0"


DRY_RUN = False

# If True, files will be organized into date-based folders.
# Example:
# Images/2026/November/photo.jpg
USE_DATE_FOLDERS = False

# If True, duplicate files are detected using file hashes.
DETECT_DUPLICATES = True

# If True, empty folders will be removed after organization.
REMOVE_EMPTY_FOLDERS = False


# ============================================================
# FILE CATEGORIES
# ============================================================

FILE_CATEGORIES = {

    "Images": {
        ".jpg", ".jpeg", ".png", ".gif", ".bmp",
        ".webp", ".svg", ".tiff", ".tif", ".ico",
        ".heic", ".raw", ".psd"
    },

    "Videos": {
        ".mp4", ".mkv", ".avi", ".mov", ".wmv",
        ".flv", ".webm", ".m4v", ".mpeg", ".mpg",
        ".3gp"
    },

    "Audio": {
        ".mp3", ".wav", ".flac", ".aac",
        ".ogg", ".m4a", ".wma", ".opus"
    },

    "Documents": {
        ".pdf", ".doc", ".docx", ".odt",
        ".txt", ".rtf", ".md"
    },

    "Spreadsheets": {
        ".xls", ".xlsx", ".csv", ".ods",
        ".tsv"
    },

    "Presentations": {
        ".ppt", ".pptx", ".odp"
    },

    "Archives": {
        ".zip", ".rar", ".7z", ".tar",
        ".gz", ".bz2", ".xz", ".iso"
    },

    "Programs": {
        ".exe", ".msi", ".app", ".deb",
        ".rpm", ".apk", ".dmg"
    },

    "Code": {
        ".py", ".js", ".jsx", ".ts", ".tsx",
        ".html", ".htm", ".css", ".scss",
        ".sass", ".java", ".c", ".cpp", ".h",
        ".hpp", ".cs", ".php", ".go", ".rs",
        ".swift", ".kt", ".kts", ".sql",
        ".json", ".xml", ".yaml", ".yml",
        ".sh", ".bat", ".cmd", ".ps1"
    },

    "Fonts": {
        ".ttf", ".otf", ".woff", ".woff2"
    },

    "Books": {
        ".epub", ".mobi", ".azw", ".azw3"
    },

    "Subtitles": {
        ".srt", ".ass", ".ssa", ".sub",
        ".vtt"
    },

    "3D": {
        ".obj", ".fbx", ".blend", ".stl",
        ".3ds", ".dae", ".gltf", ".glb"
    }
}


# ============================================================
# GLOBAL STATISTICS
# ============================================================

stats = {
    "scanned": 0,
    "moved": 0,
    "skipped": 0,
    "duplicates": 0,
    "unknown": 0,
    "errors": 0
}


# ============================================================
# LOGGING
# ============================================================

LOG_FILE = None


def setup_log(folder):
    global LOG_FILE

    LOG_FILE = folder / "organizer_log.txt"

    with open(LOG_FILE, "a", encoding="utf-8") as log:
        log.write("\n")
        log.write("=" * 70 + "\n")
        log.write("SMART FILE ORGANIZER\n")
        log.write(f"Started: {datetime.now()}\n")
        log.write("=" * 70 + "\n")


def write_log(message):

    if LOG_FILE:

        with open(LOG_FILE, "a", encoding="utf-8") as log:
            log.write(message + "\n")


# ============================================================
# HASH
# ============================================================

def calculate_hash(file_path):

    sha256 = hashlib.sha256()

    try:

        with open(file_path, "rb") as file:

            while True:

                chunk = file.read(1024 * 1024)

                if not chunk:
                    break

                sha256.update(chunk)

        return sha256.hexdigest()

    except Exception:

        return None


# ============================================================
# CATEGORY DETECTION
# ============================================================

def get_category(file_path):

    extension = file_path.suffix.lower()

    for category, extensions in FILE_CATEGORIES.items():

        if extension in extensions:
            return category

    return "Others"


# ============================================================
# SAFE FILE NAME
# ============================================================

def get_unique_path(destination):

    if not destination.exists():
        return destination

    counter = 1

    original_name = destination.stem
    extension = destination.suffix

    while True:

        new_name = f"{original_name} ({counter}){extension}"

        new_path = destination.parent / new_name

        if not new_path.exists():
            return new_path

        counter += 1


# ============================================================
# DATE FOLDER
# ============================================================

def get_date_folder(file_path):

    try:

        modified_time = file_path.stat().st_mtime

        date = datetime.fromtimestamp(modified_time)

        year = str(date.year)

        month = date.strftime("%B")

        return year, month

    except Exception:

        return "Unknown", "Unknown"


# ============================================================
# MOVE FILE
# ============================================================

def move_file(file_path, root_folder):

    global stats

    try:

        category = get_category(file_path)

        if category == "Others":
            stats["unknown"] += 1

        destination_folder = root_folder / category

        # ----------------------------------------------------
        # Date-based organization
        # ----------------------------------------------------

        if USE_DATE_FOLDERS:

            year, month = get_date_folder(file_path)

            destination_folder = (
                destination_folder /
                year /
                month
            )

        destination_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        destination = destination_folder / file_path.name

        # ----------------------------------------------------
        # Duplicate detection
        # ----------------------------------------------------

        if destination.exists():

            if DETECT_DUPLICATES:

                original_hash = calculate_hash(file_path)
                destination_hash = calculate_hash(destination)

                if (
                    original_hash is not None
                    and destination_hash is not None
                    and original_hash == destination_hash
                ):

                    print(
                        f"   ⚠ Duplicate skipped: "
                        f"{file_path.name}"
                    )

                    stats["duplicates"] += 1

                    write_log(
                        f"DUPLICATE: {file_path} -> {destination}"
                    )

                    return

            destination = get_unique_path(destination)

        # ----------------------------------------------------
        # Preview mode
        # ----------------------------------------------------

        if DRY_RUN:

            print(
                f"   [PREVIEW] "
                f"{file_path.name} "
                f"→ {destination}"
            )

            stats["moved"] += 1

            return

        # ----------------------------------------------------
        # Actual move
        # ----------------------------------------------------

        shutil.move(
            str(file_path),
            str(destination)
        )

        stats["moved"] += 1

        print(
            f"   ✓ {file_path.name} "
            f"→ {destination.relative_to(root_folder)}"
        )

        write_log(
            f"MOVED: {file_path} -> {destination}"
        )

    except Exception as error:

        stats["errors"] += 1

        print(
            f"   ✗ Error: "
            f"{file_path.name}"
        )

        write_log(
            f"ERROR: {file_path} -> {error}"
        )


# ============================================================
# FIND FILES
# ============================================================

def get_files(root_folder):

    files = []

    for item in root_folder.iterdir():

        # Ignore directories
        if item.is_dir():
            continue

        # Ignore log
        if item.name == "organizer_log.txt":
            continue

        # Ignore this script
        if item.name == Path(__file__).name:
            continue

        files.append(item)

    return files


# ============================================================
# EMPTY FOLDER CLEANUP
# ============================================================

def remove_empty_folders(root_folder):

    print("\n🧹 Checking for empty folders...")

    removed = 0

    for folder, dirs, files in os.walk(
        root_folder,
        topdown=False
    ):

        folder_path = Path(folder)

        if folder_path == root_folder:
            continue

        try:

            if not any(folder_path.iterdir()):

                folder_path.rmdir()

                removed += 1

                print(
                    f"   Removed: "
                    f"{folder_path.relative_to(root_folder)}"
                )

        except Exception:
            pass

    print(
        f"   Empty folders removed: {removed}"
    )


# ============================================================
# SUMMARY
# ============================================================

def show_summary():

    print("\n")
    print("=" * 60)
    print("                 ORGANIZATION COMPLETE")
    print("=" * 60)

    print(
        f"📄 Files scanned     : {stats['scanned']}"
    )

    print(
        f"📦 Files moved       : {stats['moved']}"
    )

    print(
        f"⚠ Duplicates         : {stats['duplicates']}"
    )

    print(
        f"❓ Unknown files     : {stats['unknown']}"
    )

    print(
        f"⏭ Skipped            : {stats['skipped']}"
    )

    print(
        f"❌ Errors             : {stats['errors']}"
    )

    print("=" * 60)

    if DRY_RUN:

        print(
            "\n👀 PREVIEW MODE:"
            "\nNo files were actually moved."
        )

    else:

        print(
            "\n✅ Files successfully organized."
        )

    if LOG_FILE:

        print(
            f"\n📝 Log:"
            f"\n{LOG_FILE}"
        )


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 60)
    print("             🧠 SMART FILE ORGANIZER")
    print(f"                    v{VERSION}")
    print("=" * 60)

    # --------------------------------------------------------
    # Detect current folder automatically
    # --------------------------------------------------------

    root_folder = Path.cwd()

    print(
        f"\n📂 Target folder:"
        f"\n{root_folder}"
    )

    print("\n⚙ Settings:")

    print(
        f"   Preview mode       : "
        f"{'ON' if DRY_RUN else 'OFF'}"
    )

    print(
        f"   Date organization  : "
        f"{'ON' if USE_DATE_FOLDERS else 'OFF'}"
    )

    print(
        f"   Duplicate detection: "
        f"{'ON' if DETECT_DUPLICATES else 'OFF'}"
    )

    # --------------------------------------------------------
    # Setup logging
    # --------------------------------------------------------

    setup_log(root_folder)

    # --------------------------------------------------------
    # Scan
    # --------------------------------------------------------

    print("\n🔍 Scanning files...")

    files = get_files(root_folder)

    stats["scanned"] = len(files)

    if not files:

        print(
            "\nℹ No files found to organize."
        )

        return

    print(
        f"\nFound {len(files)} files."
    )

    # --------------------------------------------------------
    # Organize
    # --------------------------------------------------------

    print("\n📦 Organizing...\n")

    for file_path in files:

        move_file(
            file_path,
            root_folder
        )

    # --------------------------------------------------------
    # Cleanup
    # --------------------------------------------------------

    if REMOVE_EMPTY_FOLDERS and not DRY_RUN:

        remove_empty_folders(
            root_folder
        )

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    show_summary()

    write_log(
        f"Finished: {datetime.now()}"
    )


# ============================================================
# PROGRAM ENTRY
# ============================================================

if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        print(
            "\n\n⚠ Operation cancelled by user."
        )

    except Exception as error:

        print(
            "\n❌ Fatal error:"
        )

        print(error)