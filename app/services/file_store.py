"""Private document storage (SEC-003, SEC-004). Owner: Tamim (Week 4).
Files go to STORAGE_DIR, a folder that is NEVER served as a website folder. The database keeps only a random key.
Every download goes through the API, which checks who is asking and writes an audit entry.
Not done here (Sarwar's Week 8): encryption at rest and a malware scanner (for example ClamAV)."""
import os, re, uuid

MAX_BYTES = int(os.getenv("MAX_UPLOAD_MB", "5")) * 1024 * 1024
KEY_RE = re.compile(r"^[0-9a-f]{32}\.(pdf|jpg|png)$")
_MAGIC = ((b"%PDF-", "pdf", "application/pdf"), (b"\xff\xd8\xff", "jpg", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "png", "image/png"))

def sniff(data):
    """Pure: decide the real file type from its first bytes (the file name and browser type are not trusted)."""
    for magic, ext, mime in _MAGIC:
        if data.startswith(magic):
            return ext, mime
    return None

def _root():
    root = os.path.abspath(os.getenv("STORAGE_DIR", os.path.join("instance", "private_docs")))
    os.makedirs(root, mode=0o700, exist_ok=True)
    return root

def save(data, ext):
    key = f"{uuid.uuid4().hex}.{ext}"
    with open(os.path.join(_root(), key), "xb") as f:
        f.write(data)
    return key

def path_for(key):
    if not KEY_RE.match(str(key)):            # blocks path tricks such as ../../etc/passwd
        raise ValueError("bad storage key")
    return os.path.join(_root(), key)

def delete(key):
    try:
        os.remove(path_for(key))
    except (OSError, ValueError):
        pass
