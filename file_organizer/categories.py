"""Mapping of file extensions to human-friendly category folder names."""

from __future__ import annotations

# Category name -> set of extensions (lowercase, without the leading dot).
CATEGORIES: dict[str, set[str]] = {
    "Images": {
        "jpg", "jpeg", "png", "gif", "bmp", "tiff", "tif", "webp", "svg",
        "ico", "heic", "heif", "raw", "cr2", "nef", "arw", "psd", "ai", "xcf",
    },
    "Documents": {
        "pdf", "doc", "docx", "odt", "rtf", "txt", "md", "tex", "epub",
        "mobi", "pages", "wpd",
    },
    "Spreadsheets": {
        "xls", "xlsx", "ods", "csv", "tsv", "numbers",
    },
    "Presentations": {
        "ppt", "pptx", "odp", "key",
    },
    "Audio": {
        "mp3", "wav", "flac", "aac", "ogg", "oga", "m4a", "wma", "opus",
        "aiff", "mid", "midi",
    },
    "Video": {
        "mp4", "mkv", "avi", "mov", "wmv", "flv", "webm", "m4v", "mpg",
        "mpeg", "3gp", "ts",
    },
    "Archives": {
        "zip", "rar", "7z", "tar", "gz", "bz2", "xz", "zst", "iso", "dmg",
        "tgz", "tbz2",
    },
    "Code": {
        "py", "js", "ts", "jsx", "tsx", "java", "c", "h", "cpp", "hpp", "cs",
        "go", "rs", "rb", "php", "swift", "kt", "scala", "sh", "bash", "zsh",
        "ps1", "bat", "cmd", "html", "htm", "css", "scss", "less", "json",
        "yaml", "yml", "toml", "xml", "sql", "ipynb", "lua", "r", "pl",
    },
    "Executables": {
        "exe", "msi", "app", "deb", "rpm", "appimage", "apk", "jar", "bin",
        "run", "pkg",
    },
    "Fonts": {
        "ttf", "otf", "woff", "woff2", "eot",
    },
    "Torrents": {
        "torrent",
    },
}

# Fallback category for files whose extension is unknown (or missing).
OTHER_CATEGORY = "Other"

# Reverse lookup built once at import time: extension -> category.
EXTENSION_TO_CATEGORY: dict[str, str] = {
    ext: category for category, exts in CATEGORIES.items() for ext in exts
}


def category_for(filename: str) -> str:
    """Return the category folder name for *filename* based on its extension."""
    dot = filename.rfind(".")
    if dot <= 0:  # no extension, or a dotfile like ".bashrc"
        return OTHER_CATEGORY
    ext = filename[dot + 1 :].lower()
    return EXTENSION_TO_CATEGORY.get(ext, OTHER_CATEGORY)
