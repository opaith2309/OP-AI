"""Read-only GitHub repo import for public repositories. Only api.github.com is ever contacted and only with an owner/repo
that passed a strict pattern, so a pasted URL cannot point the server anywhere else. Everything read from the repo (README,
file names, manifests) is UNTRUSTED text: it is summarised, size-capped and later wrapped as data in the prompt."""
import re

import httpx

from ...core.config import get_settings

OWNER = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})"
REPO = r"[A-Za-z0-9._-]{1,100}"
URL_RE = re.compile(rf"^(?:https?://(?:www\.)?github\.com/)?({OWNER})/({REPO}?)(?:\.git)?(?:[/?#].*)?$")
SKIP_DIRS = {"node_modules", ".git", "dist", "build", "__pycache__", ".next", "venv", ".venv", "vendor", "target", ".idea", ".vscode"}
MANIFESTS = ("package.json", "requirements.txt", "pyproject.toml", "pom.xml", "build.gradle", "go.mod", "Gemfile", "composer.json",
             "pubspec.yaml", "Cargo.toml", "Dockerfile", "docker-compose.yml", "vercel.json", "render.yaml", "railway.json", "firebase.json")
RAW = "application/vnd.github.raw+json"


class GitHubError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


def parse_repo(url: str) -> tuple[str, str]:
    m = URL_RE.match((url or "").strip())
    if not m or m.group(2) in (".", "..") or m.group(2).endswith("."):
        raise ValueError("Paste a link like https://github.com/owner/repo")
    return m.group(1), m.group(2)


# name -> (layer, stack option exactly as listed in the Projects page). Matched against manifest text as whole words.
DETECT = [
    ("frontend", "Next.js", r"next"), ("frontend", "Vue", r"vue"), ("frontend", "React Native", r"react-native"),
    ("frontend", "Flutter", r"flutter"), ("frontend", "Tailwind CSS", r"tailwindcss"), ("frontend", "shadcn/ui", r"shadcn|@radix-ui"),
    ("backend", "FastAPI (Python)", r"fastapi"), ("backend", "Django", r"django"), ("backend", "Flask", r"flask"),
    ("backend", "Node.js + Express", r"express"), ("backend", "NestJS", r"@nestjs"), ("backend", "Spring Boot", r"spring-boot"),
    ("backend", "Firebase Functions", r"firebase-functions"),
    ("db", "PostgreSQL", r"psycopg2?|asyncpg|pg|postgres(?:ql)?"), ("db", "MySQL", r"mysql2?|pymysql"), ("db", "MongoDB", r"mongoose|mongodb|pymongo"),
    ("db", "Firebase Firestore", r"firestore"), ("db", "SQLite", r"sqlite3?"), ("db", "Supabase", r"supabase|@supabase/supabase-js"), ("db", "Redis", r"redis"),
    ("rag", "LangChain", r"langchain"), ("rag", "LlamaIndex", r"llama-index|llama_index"), ("rag", "Chroma", r"chromadb"),
    ("rag", "pgvector", r"pgvector"), ("rag", "Pinecone", r"pinecone"), ("rag", "Qdrant", r"qdrant"), ("rag", "Claude API", r"anthropic"),
    ("rag", "OpenAI API", r"openai"), ("rag", "Gemini API", r"google-generativeai|@google/generative-ai|google-genai"), ("rag", "Ollama (local)", r"ollama"),
]
FILE_DETECT = [("deploy", "Docker", "Dockerfile"), ("deploy", "Vercel", "vercel.json"), ("deploy", "Render", "render.yaml"),
               ("deploy", "Railway", "railway.json"), ("deploy", "Firebase Hosting", "firebase.json")]


def detect_stack(paths: list[str], manifests: dict[str, str]) -> dict[str, list[str]]:
    blob = "\n".join(manifests.values()).lower()
    found: dict[str, list[str]] = {k: [] for k in ("db", "backend", "rag", "frontend", "deploy")}
    names = {p.rsplit("/", 1)[-1] for p in paths}
    hit = lambda pat: re.search(rf'(?<![\w@/.-])(?:{pat})(?![\w-])', blob)  # noqa: E731
    for layer, opt, pat in DETECT:
        if hit(pat):
            found[layer].append(opt)
    if hit(r"react") and hit(r"vite"):
        found["frontend"].insert(0, "React + Vite")
    if "index.html" in names and not found["frontend"] and not any(n in names for n in ("package.json", "pubspec.yaml")):
        found["frontend"].append("Plain HTML/CSS/JS")
    for layer, opt, fname in FILE_DETECT:
        if fname in names:
            found[layer].append(opt)
    if any(p.startswith(".github/workflows/") for p in paths):
        found["deploy"].append("GitHub Actions")
    return {k: list(dict.fromkeys(v)) for k, v in found.items()}


def _client() -> httpx.Client:
    s = get_settings()
    h = {"Accept": "application/vnd.github+json", "User-Agent": "opai-project-studio", "X-GitHub-Api-Version": "2022-11-28"}
    if s.github_token:
        h["Authorization"] = f"Bearer {s.github_token}"
    return httpx.Client(base_url="https://api.github.com", headers=h, timeout=10.0, follow_redirects=False)


def _check(r: httpx.Response) -> None:
    if r.status_code == 404:
        raise GitHubError("Repository not found. It may be private: only public repositories can be imported right now.", 404)
    if r.status_code in (403, 429):
        raise GitHubError("GitHub is rate limiting this server. Try again in a few minutes.", 503)
    if r.status_code >= 400:
        raise GitHubError("GitHub could not be reached. Try again.", 502)


def _text(r: httpx.Response, n: int) -> str:
    return r.text[:n] if r.status_code == 200 else ""


def interesting(paths: list[str]) -> list[str]:
    """A readable sample of the tree: skip vendored/build folders and keep shallow paths first."""
    keep = [p for p in paths if not (set(p.split("/")[:-1]) & SKIP_DIRS) and not p.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".lock", ".svg", ".woff", ".woff2", ".ttf", ".mp4"))]
    keep.sort(key=lambda p: (p.count("/"), p))
    return keep[:120]


def fetch(owner: str, repo: str) -> dict:
    try:
        with _client() as c:
            meta = c.get(f"/repos/{owner}/{repo}")
            _check(meta)
            m = meta.json()
            if m.get("private"):
                raise GitHubError("Repository not found. It may be private: only public repositories can be imported right now.", 404)
            branch = m.get("default_branch") or "main"
            tree = c.get(f"/repos/{owner}/{repo}/git/trees/{branch}", params={"recursive": "1"})
            _check(tree)
            t = tree.json()
            paths = [x["path"] for x in t.get("tree", []) if x.get("type") == "blob" and isinstance(x.get("path"), str)]
            readme = _text(c.get(f"/repos/{owner}/{repo}/readme", headers={"Accept": RAW}), 3500)
            manifests: dict[str, str] = {}
            for path in sorted((p for p in paths if p.rsplit("/", 1)[-1] in MANIFESTS and p.count("/") <= 1 and not (set(p.split("/")[:-1]) & SKIP_DIRS)),
                               key=lambda p: (p.count("/"), p))[:8]:
                body = _text(c.get(f"/repos/{owner}/{repo}/contents/{path}", headers={"Accept": RAW}, params={"ref": branch}), 2500)
                if body:
                    manifests[path] = body
    except httpx.HTTPError:
        raise GitHubError("GitHub could not be reached. Try again.", 502) from None
    except (ValueError, KeyError, TypeError):
        raise GitHubError("GitHub sent an unexpected response.", 502) from None
    return {"meta": m, "paths": paths, "truncated": bool(t.get("truncated")), "readme": readme, "manifests": manifests, "branch": branch}


def context_text(info: dict) -> str:
    m = info["meta"]
    lines = [f"Repository: {m.get('full_name')}", f"Description: {(m.get('description') or '(none)')[:300]}",
             f"Main language: {m.get('language') or 'unknown'}. Default branch: {info['branch']}. Files: {len(info['paths'])}{'+' if info['truncated'] else ''}."]
    if m.get("topics"):
        lines.append("Topics: " + ", ".join(str(x) for x in m["topics"][:12]))
    lines += ["", "File tree (sample):", *interesting(info["paths"])[:80]]
    for path, body in info["manifests"].items():
        lines += ["", f"--- {path} ---", body[:1800]]
    if info["readme"]:
        lines += ["", "--- README (excerpt) ---", info["readme"][:2500]]
    return "\n".join(lines)[:9000]


def import_repo(owner: str, repo: str) -> dict:
    info = fetch(owner, repo)
    m = info["meta"]
    return {
        "url": f"https://github.com/{m.get('full_name') or f'{owner}/{repo}'}",
        "name": m.get("name") or repo,
        "description": (m.get("description") or "")[:300],
        "language": m.get("language"),
        "stars": m.get("stargazers_count", 0),
        "files": len(info["paths"]),
        "top_level": sorted({p.split("/")[0] for p in info["paths"] if p.split("/")[0] not in SKIP_DIRS})[:30],
        "detected": detect_stack(info["paths"], info["manifests"]),
        "context": context_text(info),
    }
