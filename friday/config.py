"""Friday ki settings: .env file se parhti hai (koi extra package nahi chahiye).

Kisi bhi key ko code mein mat likho. .env.example ko copy karke .env banao.
"""
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_env(path):
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            # Jo cheez system mein pehle se set hai, wo .env se upar rahegi
            if key and key not in os.environ:
                os.environ[key] = value


_load_env(os.path.join(ROOT, ".env"))


def get(name, default=""):
    return os.environ.get(name, default).strip()


def tesseract_path():
    """Tesseract ka rasta: .env -> PATH -> Windows ka default."""
    custom = get("TESSERACT_CMD")
    if custom and os.path.exists(custom):
        return custom
    found = shutil.which("tesseract")
    if found:
        return found
    return r"C:\Program Files\Tesseract-OCR\tesseract.exe"