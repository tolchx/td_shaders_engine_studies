"""
Build catalog.json for all 653 glsl-studies and 347 showcases.
Run once to index all shaders, uniforms, defaults, and preview images.
"""
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(r"C:\Users\Tolch\Documents\AI_Code\glsl_studies\glsl-studies-repo")
OUT_PATH = Path(r"C:\Users\Tolch\Documents\AI_Code\glsl_studies\td_engine\catalog.json")

sys.path.insert(0, str(REPO_ROOT / "tools"))
import studies as repo_studies  # noqa: E402


UNIFORM_RE = re.compile(r"^\s*uniform\s+(?:highp\s+|mediump\s+|lowp\s+)?(float|int|bool|vec2|vec3|vec4)\s+([^;]+);", re.M)
SKIP_UNIFORMS = {
    "uTime", "uResolution",
    "iResolution", "iTime", "iTimeDelta", "iFrameRate", "iFrame",
    "iMouse", "iDate", "iChannelTime", "iChannelResolution",
}


def extract_uniforms(src: str):
    found = []
    seen = set()
    for m in UNIFORM_RE.finditer(src):
        utype = m.group(1)
        names_part = m.group(2)
        for raw in names_part.split(","):
            name = raw.strip().split("=")[0].strip()
            if "[" in name:
                name = name.split("[")[0].strip()
            if name and name not in SKIP_UNIFORMS and name not in seen:
                seen.add(name)
                found.append({"name": name, "type": utype})
    return found


def build():
    catalog = []
    # 1. 653 Studies
    s_dict = repo_studies.catalog()
    for key, item in s_dict.items():
        live_path = item["live"]
        src = (REPO_ROOT / live_path).read_text(encoding="utf-8")
        group = key.split("/")[0]
        uniforms = extract_uniforms(src)
        defs = repo_studies.defaults(key)
        defs.pop("uTime", None)
        catalog.append({
            "id": key,
            "category": "study",
            "group": group,
            "title": item["title"],
            "live": live_path,
            "preview": item["preview"] if (REPO_ROOT / item["preview"]).is_file() else "",
            "uniforms": uniforms,
            "defaults": defs,
        })

    # 2. 347 Showcases
    showcases_dir = REPO_ROOT / "showcases"
    for p in sorted(showcases_dir.rglob("*.glsl")):
        rel = p.relative_to(REPO_ROOT).as_posix()
        parts = p.relative_to(showcases_dir).parts
        sub_group = parts[0] if len(parts) > 1 else "misc"
        stem = p.stem
        # Clean title from fn-155-buildingProfile -> Building Profile
        clean_title = re.sub(r"^fn-\d+-", "", stem)
        clean_title = re.sub(r"([a-z])([A-Z])", r"\1 \2", clean_title).replace("_", " ").strip().title()
        src = p.read_text(encoding="utf-8", errors="ignore")
        uniforms = extract_uniforms(src)
        catalog.append({
            "id": f"showcase/{sub_group}/{stem}",
            "category": "showcase",
            "group": f"showcase_{sub_group}",
            "title": clean_title or stem,
            "live": rel,
            "preview": "",
            "uniforms": uniforms,
            "defaults": {},
        })

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=None), encoding="utf-8")
    print(f"Built catalog.json with {len(catalog)} shaders ({len(s_dict)} studies + {len(catalog) - len(s_dict)} showcases).")


if __name__ == "__main__":
    build()
