"""
TouchDesigner GLSL-Studies Engine & Transpiler.
Supports all 653 glsl-studies + 348 Shader Skills showcases.
"""
import json
import math
import re
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = ENGINE_DIR.parent
REPO_ROOT = PROJECT_ROOT / "glsl-studies-repo"
CATALOG_PATH = ENGINE_DIR / "catalog.json"
FAVORITES_PATH = ENGINE_DIR / "favorites.json"
PRESETS_PATH = ENGINE_DIR / "presets.json"
SHOWCASE_THUMBS_DIR = ENGINE_DIR / "showcase_thumbs"
CUSTOM_SHADERS_DIR = ENGINE_DIR / "custom_shaders"
RECORDINGS_DIR = PROJECT_ROOT / "recordings"

_CATALOG_CACHE = None
_BY_ID_CACHE = None
_FAVORITES_CACHE = None


def load_presets():
    if PRESETS_PATH.is_file():
        try:
            return json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_presets(data: dict):
    PRESETS_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def save_custom_shader(shader_id: str, glsl_text: str, title_suffix: str = "Custom"):
    """Save a modified GLSL shader into td_engine/custom_shaders/ and register it in catalog cache."""
    CUSTOM_SHADERS_DIR.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^a-zA-Z0-9_]+", "_", shader_id).strip("_")
    idx = 1
    while (CUSTOM_SHADERS_DIR / f"{safe}_{idx:02d}.glsl").is_file():
        idx += 1
    fname = f"{safe}_{idx:02d}.glsl"
    out_file = CUSTOM_SHADERS_DIR / fname
    out_file.write_text(glsl_text, encoding="utf-8")

    new_id = f"custom/{safe}_{idx:02d}"
    meta = {
        "id": new_id,
        "category": "study",
        "group": "custom",
        "title": f"{safe.replace('_', ' ').title()} ({title_suffix} {idx})",
        "live": str(out_file),
        "preview": "",
        "uniforms": [],
        "defaults": {},
        "is_custom": True,
    }
    cat = load_catalog()
    cat.insert(0, meta)
    _BY_ID_CACHE[new_id] = meta
    return meta


def load_favorites():
    global _FAVORITES_CACHE
    if _FAVORITES_CACHE is None:
        if FAVORITES_PATH.is_file():
            try:
                _FAVORITES_CACHE = set(json.loads(FAVORITES_PATH.read_text(encoding="utf-8")))
            except Exception:
                _FAVORITES_CACHE = set()
        else:
            _FAVORITES_CACHE = set()
    return _FAVORITES_CACHE


def save_favorites():
    favs = load_favorites()
    FAVORITES_PATH.write_text(json.dumps(sorted(favs), indent=2), encoding="utf-8")


def is_favorite(shader_id: str) -> bool:
    return shader_id in load_favorites()


def toggle_favorite(shader_id: str) -> bool:
    if not shader_id:
        return False
    favs = load_favorites()
    if shader_id in favs:
        favs.remove(shader_id)
        state = False
    else:
        favs.add(shader_id)
        state = True
    save_favorites()
    return state


def get_preview_file(item) -> str:
    if item.get("preview"):
        p = REPO_ROOT / item["preview"]
        if p.is_file():
            return str(p)
    # Check cached showcase thumbnail
    safe = item["id"].replace("/", "__") + ".jpg"
    tp = SHOWCASE_THUMBS_DIR / safe
    if tp.is_file():
        return str(tp)
    return ""


def load_catalog():
    global _CATALOG_CACHE, _BY_ID_CACHE
    if _CATALOG_CACHE is None:
        _CATALOG_CACHE = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        # Also load any user-saved custom shaders from td_engine/custom_shaders/
        if CUSTOM_SHADERS_DIR.is_dir():
            for p in sorted(CUSTOM_SHADERS_DIR.glob("*.glsl")):
                cid = f"custom/{p.stem}"
                _CATALOG_CACHE.insert(0, {
                    "id": cid,
                    "category": "study",
                    "group": "custom",
                    "title": p.stem.replace("_", " ").title(),
                    "live": str(p),
                    "preview": "",
                    "uniforms": [],
                    "defaults": {},
                    "is_custom": True,
                })
        _BY_ID_CACHE = {item["id"]: item for item in _CATALOG_CACHE}
    return _CATALOG_CACHE


def get_shader_meta(shader_id: str):
    load_catalog()
    return _BY_ID_CACHE.get(shader_id)


def get_groups():
    cat = load_catalog()
    groups = sorted({item["group"] for item in cat})
    return ["ALL", "★ FAVORITES"] + groups


def filter_catalog(group: str = "ALL", query: str = ""):
    cat = load_catalog()
    favs = load_favorites() if group == "★ FAVORITES" else None
    q = (query or "").strip().lower()
    words = [w for w in q.split() if w]
    res = []
    for item in cat:
        if group == "★ FAVORITES":
            if item["id"] not in favs:
                continue
        elif group and group != "ALL" and item["group"] != group:
            continue
        if words:
            hay = f"{item['id']} {item['group']} {item['title']}".lower()
            if not all(w in hay for w in words):
                continue
        res.append(item)
    return res


_INT_BOOL_UNIFORM_RE = re.compile(
    r"^(\s*)uniform\s+(?:highp\s+|mediump\s+|lowp\s+)?(int|bool)\s+([^;]+);\s*(//.*)?$"
)

_SKIP_CONST_NAMES = {
    "PI", "TAU", "TWO_PI", "HALF_PI", "INV_PI", "E", "EPS", "EPSILON",
    "INF", "INFINITY", "FAR", "NEAR", "DEG2RAD", "RAD2DEG", "MAX_DIST",
    "MIN_DIST", "MAX_STEPS", "STEPS", "ITER", "ITERATIONS", "AA", "NS",
    "STEEL", "BRASS", "OXIDE", "GROUND", "SKY", "NONE", "MAT_NONE",
}

_CONST_FLOAT_LINE_RE = re.compile(r"^\s*const\s+float\s+([^;]+);\s*(//.*)?$")
_CONST_VEC2_LINE_RE = re.compile(r"^\s*const\s+vec2\s+([^;]+);\s*(//.*)?$")
_CONST_VEC3_LINE_RE = re.compile(r"^\s*const\s+vec3\s+([^;]+);\s*(//.*)?$")
_DEFINE_FLOAT_RE = re.compile(r"^\s*#define\s+([A-Za-z_][A-Za-z0-9_]*)\s+([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*(?://.*)?$")
_FLOAT_ASSIGN_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)$")
_VEC2_ASSIGN_RE = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*vec2\(\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*,\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*\)$"
)
_VEC3_ASSIGN_RE = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*vec3\(\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*,\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*,\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*\)$"
)


def _is_safe_const(name: str, full_src: str, line_idx: int, all_lines: list, check_shadow: bool = False) -> bool:
    if name in _SKIP_CONST_NAMES or name.endswith("_MAX") or name.endswith("_MIN"):
        return False
    if len(name) <= 2:
        return False
    if re.search(rf"\[\s*{re.escape(name)}\s*\]", full_src):
        return False
    if re.search(rf"#\s*(?:if|elif)\b[^\n]*\b{re.escape(name)}\b", full_src):
        return False
    for j, ln in enumerate(all_lines):
        if j != line_idx and "const " in ln and re.search(rf"\b{re.escape(name)}\b", ln):
            return False
    if check_shadow:
        if re.search(rf"\.{re.escape(name)}\b", full_src):
            return False
        if re.search(rf"(?:float|int|vec2|vec3|vec4|bool)\s+{re.escape(name)}\s*[,)=;]", full_src):
            return False
    return True


def transpile_to_td(source_text: str, category: str = "study", extract_consts: bool = True):
    """
    Transpile GLSL ES 3.00 (study or showcase) to TouchDesigner GLSL 3.30+.
    Scope-safely promotes `const float` / `const vec2` / `const vec3` and safe `#define`s
    into live TouchDesigner uniforms without macro-polluting struct fields or local variables.
    """
    out_lines = []
    int_bool_renames = {}  # original_name -> (td_float_name, 'int'|'bool')
    extracted_consts = []  # list of {'name': orig_name, 'td_name': uniform_name, 'type': 'float'|'vec2'|'vec3', 'default': ...}

    if category == "showcase":
        out_lines.append("#define iChannel0 sTD2DInputs[0]")
        out_lines.append("#define iChannel1 sTD2DInputs[1]")
        out_lines.append("#define iChannel2 sTD2DInputs[2]")
        out_lines.append("#define iChannel3 sTD2DInputs[3]")
        out_lines.append("const float iChannelTime[4] = float[4](0.0, 0.0, 0.0, 0.0);")
        out_lines.append("const vec3 iChannelResolution[4] = vec3[4](vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0));")

    src_lines = source_text.splitlines()
    brace_depth = 0
    seen_consts = set()
    top_uniform_decls = []

    for idx, line in enumerate(src_lines):
        s = line.strip()
        if s.startswith("#version "):
            continue
        if s.startswith("precision "):
            continue
        if category == "showcase" and s.startswith("uniform ") and any(
            ch in s for ch in ("iChannel0", "iChannel1", "iChannel2", "iChannel3", "iChannelTime", "iChannelResolution")
        ):
            continue

        code_part = line.split("//")[0]

        # Numeric #define NAME <float> (only when no struct/local collision)
        if extract_consts and len(extracted_consts) < 12:
            md = _DEFINE_FLOAT_RE.match(line)
            if md:
                cname, cval = md.group(1), float(md.group(2))
                if (
                    cname not in seen_consts
                    and "." in md.group(2)
                    and _is_safe_const(cname, source_text, idx, src_lines, check_shadow=True)
                ):
                    seen_consts.add(cname)
                    td_cname = f"u_c_{cname}"
                    extracted_consts.append({"name": cname, "td_name": td_cname, "type": "float", "default": cval})
                    top_uniform_decls.append(f"uniform float {td_cname};")
                    out_lines.append(f"#define {cname} {td_cname}")
                    brace_depth += code_part.count("{") - code_part.count("}")
                    continue

        # Safe const float / vec2 / vec3 (top-level -> uniform directly; local -> inline non-const)
        allow_here = extract_consts and ((brace_depth == 0) or ("const " in code_part))
        if allow_here and len(extracted_consts) < 12:
            mf = _CONST_FLOAT_LINE_RE.match(line)
            if mf:
                parts = [p.strip() for p in mf.group(1).split(",")]
                parsed = []
                ok = True
                for p in parts:
                    am = _FLOAT_ASSIGN_RE.match(p)
                    if not am:
                        ok = False
                        break
                    cname, cval = am.group(1), float(am.group(2))
                    if brace_depth > 0 and len(cname) < 4:
                        ok = False
                        break
                    if cname in seen_consts or not _is_safe_const(cname, source_text, idx, src_lines):
                        ok = False
                        break
                    parsed.append((cname, cval))
                if ok and parsed:
                    repl_lines = []
                    for cname, cval in parsed:
                        if len(extracted_consts) >= 12:
                            continue
                        seen_consts.add(cname)
                        if brace_depth == 0:
                            extracted_consts.append({"name": cname, "td_name": cname, "type": "float", "default": cval})
                            repl_lines.append(f"uniform float {cname};")
                        else:
                            td_cname = f"u_c_{cname}"
                            extracted_consts.append({"name": cname, "td_name": td_cname, "type": "float", "default": cval})
                            top_uniform_decls.append(f"uniform float {td_cname};")
                            repl_lines.append(f"float {cname} = {td_cname};")
                    if len(repl_lines) == len(parsed):
                        out_lines.extend(repl_lines)
                        brace_depth += code_part.count("{") - code_part.count("}")
                        continue

            mv2 = _CONST_VEC2_LINE_RE.match(line)
            if mv2 and brace_depth == 0:
                raw_part = mv2.group(1)
                parts, cur, pdepth = [], [], 0
                for ch in raw_part:
                    if ch == "(": pdepth += 1
                    elif ch == ")": pdepth -= 1
                    if ch == "," and pdepth == 0:
                        parts.append("".join(cur).strip()); cur = []
                    else:
                        cur.append(ch)
                if cur: parts.append("".join(cur).strip())
                parsed, ok = [], True
                for p in parts:
                    am = _VEC2_ASSIGN_RE.match(p)
                    if not am: ok = False; break
                    cname = am.group(1)
                    cval = [float(am.group(2)), float(am.group(3))]
                    if cname in seen_consts or not _is_safe_const(cname, source_text, idx, src_lines):
                        ok = False; break
                    parsed.append((cname, cval))
                if ok and parsed:
                    repl_lines = []
                    for cname, cval in parsed:
                        if len(extracted_consts) >= 12: continue
                        seen_consts.add(cname)
                        extracted_consts.append({"name": cname, "td_name": cname, "type": "vec2", "default": cval})
                        repl_lines.append(f"uniform vec2 {cname};")
                    if len(repl_lines) == len(parsed):
                        out_lines.extend(repl_lines)
                        brace_depth += code_part.count("{") - code_part.count("}")
                        continue

            mv = _CONST_VEC3_LINE_RE.match(line)
            if mv:
                raw_part = mv.group(1)
                parts, cur, pdepth = [], [], 0
                for ch in raw_part:
                    if ch == "(": pdepth += 1
                    elif ch == ")": pdepth -= 1
                    if ch == "," and pdepth == 0:
                        parts.append("".join(cur).strip()); cur = []
                    else:
                        cur.append(ch)
                if cur: parts.append("".join(cur).strip())

                parsed, ok = [], True
                for p in parts:
                    am = _VEC3_ASSIGN_RE.match(p)
                    if not am: ok = False; break
                    cname = am.group(1)
                    cval = [float(am.group(2)), float(am.group(3)), float(am.group(4))]
                    if brace_depth > 0 and len(cname) < 4:
                        ok = False; break
                    if cname in seen_consts or not _is_safe_const(cname, source_text, idx, src_lines):
                        ok = False; break
                    parsed.append((cname, cval))
                if ok and parsed:
                    repl_lines = []
                    for cname, cval in parsed:
                        if len(extracted_consts) >= 12: continue
                        seen_consts.add(cname)
                        if brace_depth == 0:
                            extracted_consts.append({"name": cname, "td_name": cname, "type": "vec3", "default": cval})
                            repl_lines.append(f"uniform vec3 {cname};")
                        else:
                            td_cname = f"u_c_{cname}"
                            extracted_consts.append({"name": cname, "td_name": td_cname, "type": "vec3", "default": cval})
                            top_uniform_decls.append(f"uniform vec3 {td_cname};")
                            repl_lines.append(f"vec3 {cname} = {td_cname};")
                    if len(repl_lines) == len(parsed):
                        out_lines.extend(repl_lines)
                        brace_depth += code_part.count("{") - code_part.count("}")
                        continue

        brace_depth += code_part.count("{") - code_part.count("}")

        m = _INT_BOOL_UNIFORM_RE.match(line)
        if m:
            indent, utype, names_part, comment = m.groups()
            comment = comment or ""
            decls = []
            defines = []
            for raw in names_part.split(","):
                name = raw.strip().split("=")[0].strip()
                if not name:
                    continue
                td_name = f"{name}_td"
                int_bool_renames[name] = (td_name, utype)
                decls.append(f"uniform float {td_name};")
                if utype == "int":
                    defines.append(f"#define {name} int({td_name})")
                else:
                    defines.append(f"#define {name} ({td_name} > 0.5)")
            out_lines.append(f"{indent}{' '.join(decls)} {comment}")
            out_lines.extend(defines)
            continue

        out_lines.append(line)

    final_src = "\n".join(top_uniform_decls + out_lines) + "\n"
    return final_src, int_bool_renames, extracted_consts


def orbit_vec3(base_pos, target, yaw, pitch, zoom, axis_idx, up="y"):
    """Orbit base_pos around target by yaw (rad), pitch (rad), and zoom factor."""
    dx = base_pos[0] - target[0]
    dy = base_pos[1] - target[1]
    dz = base_pos[2] - target[2]
    r = math.sqrt(dx * dx + dy * dy + dz * dz)
    if r < 1e-6:
        return base_pos[axis_idx]
    nr = r * max(0.2, min(4.0, zoom))
    if up == "z":
        # Z-up spherical coordinates (used by mechanical/* CAMERA/TARGET)
        theta = math.atan2(dy, dx) + yaw
        phi = math.asin(max(-0.999, min(0.999, dz / r))) + pitch
        phi = max(-1.45, min(1.45, phi))
        cp = math.cos(phi)
        nx = target[0] + nr * cp * math.cos(theta)
        ny = target[1] + nr * cp * math.sin(theta)
        nz = target[2] + nr * math.sin(phi)
        return (nx, ny, nz)[axis_idx]
    # Y-up spherical coordinates
    theta = math.atan2(dx, dz) + yaw
    phi = math.asin(max(-0.999, min(0.999, dy / r))) + pitch
    phi = max(-1.45, min(1.45, phi))
    cp = math.cos(phi)
    nx = target[0] + nr * cp * math.sin(theta)
    ny = target[1] + nr * math.sin(phi)
    nz = target[2] + nr * cp * math.cos(theta)
    return (nx, ny, nz)[axis_idx]


def apply_shader_to_slot(slot_comp, shader_id: str, activate: bool = True):
    """
    Load, transpile, and bind a shader into a TD slot COMP.
    """
    meta = get_shader_meta(shader_id)
    if not meta:
        return False, f"Unknown shader_id: {shader_id}"

    live_p = Path(meta["live"])
    glsl_path = live_p if live_p.is_absolute() else (REPO_ROOT / meta["live"])
    if not glsl_path.is_file():
        return False, f"Missing file: {glsl_path}"

    raw_src = glsl_path.read_text(encoding="utf-8", errors="ignore")
    td_src, int_bool_renames, extracted_consts = transpile_to_td(raw_src, meta["category"])

    frag_dat = slot_comp.op("frag_dat")
    glsl_top = slot_comp.op("glsl")
    if not frag_dat or not glsl_top:
        return False, f"Slot {slot_comp.path} missing frag_dat or glsl"

    frag_dat.text = td_src

    # Build uniform bindings for glslmultiTOP vec sequence
    bindings = []

    if meta["category"] == "showcase":
        bindings.append(("iTime", ("expr", "parent().par.Timeval.eval()"), None, None, None))
        bindings.append(("iResolution", ("expr", "me.par.resolutionw"), ("expr", "me.par.resolutionh"), ("val", 1.0), None))
        bindings.append(("iTimeDelta", ("val", 1.0 / 60.0), None, None, None))
        bindings.append(("iFrameRate", ("val", 60.0), None, None, None))
        bindings.append(("iFrame_td", ("expr", "absTime.frame"), None, None, None))
        bindings.append(("iDate", ("val", 2026.0), ("val", 12.0), ("val", 14.0), ("expr", "absTime.seconds")))
        bindings.append((
            "iMouse",
            ("expr", "op('/project1/glsl_studies_studio').par.Mouseu.eval() * me.par.resolutionw"),
            ("expr", "op('/project1/glsl_studies_studio').par.Mousev.eval() * me.par.resolutionh"),
            ("expr", "(1 if op('/project1/glsl_studies_studio').par.Mousedown.eval() else -1) * op('/project1/glsl_studies_studio').par.Clicku.eval() * me.par.resolutionw"),
            ("expr", "(1 if op('/project1/glsl_studies_studio').par.Mousedown.eval() else -1) * op('/project1/glsl_studies_studio').par.Clickv.eval() * me.par.resolutionh"),
        ))
    else:
        bindings.append(("uTime", ("expr", "parent().par.Timeval.eval()"), None, None, None))
        bindings.append(("uResolution", ("expr", "me.par.resolutionw"), ("expr", "me.par.resolutionh"), None, None))

    defs = meta.get("defaults", {})

    # Dynamically rebuild the 'Uniforms' custom page with ONLY the uniforms this shader uses
    for cp in list(slot_comp.customPages):
        if cp.name == "Uniforms":
            cp.destroy()
            break

    upage = slot_comp.appendCustomPage("Uniforms")
    created_pars = {}  # uname -> (par_name, utype)
    seen_pnames = set()

    scalar_specs = {
        "uOpen": ("Cutaway (uOpen)", 0.0, 0.0, 1.0, "float"),
        "uSlide": ("Slide (uSlide)", 0.0, 0.0, 1.0, "float"),
        "uExposure": ("Exposure", 1.0, 0.1, 3.0, "float"),
        "uSeed": ("Seed", 0.0, 0.0, 10.0, "float"),
        "uLoop": ("Loop", 0.0, 0.0, 1.0, "float"),
        "uCamFov": ("Camera FOV", 45.0, 15.0, 110.0, "float"),
        "uInternalLight": ("Internal Light", 0.5, 0.0, 2.0, "float"),
        "uCamMode": ("Cam Mode", 0, 0, 5, "int"),
        "uLightMode": ("Light Mode", 0, 0, 5, "int"),
        "uLightPreset": ("Light Preset", 0, 0, 5, "int"),
        "uLight": ("Light", 0, 0, 5, "int"),
        "uLightMask": ("Light Mask", 7, 0, 15, "int"),
        "uView": ("View Mode", 0, 0, 5, "int"),
        "uDebug": ("Debug Mode", 0, 0, 5, "int"),
        "uDebugMode": ("Debug Mode", 0, 0, 5, "int"),
        "uReference": ("Reference", 0, 0, 1, "bool"),
    }

    for u in meta.get("uniforms", []):
        uname = u["name"]
        utype = u["type"]
        if uname in ("uCamPos", "uEye", "uCamTarget", "uTarget"):
            continue
        # Valid TD custom par name: Capitalized alphanumeric
        p_name = "U" + re.sub(r"[^a-zA-Z0-9]", "", uname).lower()
        if p_name in seen_pnames:
            continue
        seen_pnames.add(p_name)

        if uname in scalar_specs:
            plabel, dval, mn, mx, kind = scalar_specs[uname]
            if uname in defs:
                dval = defs[uname]
            if kind == "float":
                p = upage.appendFloat(p_name, label=plabel)[0]
                p.default = float(dval)
                p.val = float(dval)
                p.min, p.max = mn, mx
                p.normMin, p.normMax = mn, mx
            elif kind == "bool":
                p = upage.appendToggle(p_name, label=plabel)[0]
                p.default = bool(dval)
                p.val = bool(dval)
            else:
                p = upage.appendInt(p_name, label=plabel)[0]
                p.default = int(dval)
                p.val = int(dval)
                p.min, p.max = mn, mx
                p.normMin, p.normMax = mn, mx
            created_pars[uname] = (p_name, kind)
        elif utype == "vec3":
            dval = defs.get(uname, [0.5, 0.5, 0.5])
            if "color" in uname.lower() or "bg" in uname.lower():
                p = upage.appendRGB(p_name, label=uname)
            else:
                p = upage.appendXYZ(p_name, label=uname)
            for idx_c, comp_par in enumerate(p):
                v = float(dval[idx_c]) if isinstance(dval, (list, tuple)) and idx_c < len(dval) else 0.0
                comp_par.default = v
                comp_par.val = v
            created_pars[uname] = (p_name, "vec3")
        elif utype in ("int", "bool"):
            dval = defs.get(uname, 0)
            p = upage.appendInt(p_name, label=uname)[0]
            p.default = int(dval)
            p.val = int(dval)
            p.min, p.max = 0, 10
            p.normMin, p.normMax = 0, 10
            created_pars[uname] = (p_name, "int")
        elif utype == "float":
            dval = defs.get(uname, 0.0)
            p = upage.appendFloat(p_name, label=uname)[0]
            p.default = float(dval)
            p.val = float(dval)
            p.min, p.max = -5.0, 5.0
            p.normMin, p.normMax = 0.0, 1.0
            created_pars[uname] = (p_name, "float")

    for u in meta.get("uniforms", []):
        uname = u["name"]
        utype = u["type"]
        if uname in int_bool_renames:
            bind_name = int_bool_renames[uname][0]
        else:
            bind_name = uname

        if uname in ("uCamPos", "uEye"):
            base_pos = defs.get(uname, [0.0, 1.5, 4.0])
            tgt_key = "uCamTarget" if uname == "uCamPos" else "uTarget"
            tgt = defs.get(tgt_key, [0.0, 0.0, 0.0])
            bp = (float(base_pos[0]), float(base_pos[1]), float(base_pos[2]))
            tg = (float(tgt[0]), float(tgt[1]), float(tgt[2]))
            bindings.append((
                bind_name,
                ("expr", f"op('/project1/glsl_studies_studio/engine/controller').module.gs.orbit_vec3({bp}, {tg}, op('/project1/glsl_studies_studio').par.Camyaw.eval(), op('/project1/glsl_studies_studio').par.Campitch.eval(), op('/project1/glsl_studies_studio').par.Camzoom.eval(), 0)"),
                ("expr", f"op('/project1/glsl_studies_studio/engine/controller').module.gs.orbit_vec3({bp}, {tg}, op('/project1/glsl_studies_studio').par.Camyaw.eval(), op('/project1/glsl_studies_studio').par.Campitch.eval(), op('/project1/glsl_studies_studio').par.Camzoom.eval(), 1)"),
                ("expr", f"op('/project1/glsl_studies_studio/engine/controller').module.gs.orbit_vec3({bp}, {tg}, op('/project1/glsl_studies_studio').par.Camyaw.eval(), op('/project1/glsl_studies_studio').par.Campitch.eval(), op('/project1/glsl_studies_studio').par.Camzoom.eval(), 2)"),
                None,
            ))
        elif uname in created_pars:
            p_name, kind = created_pars[uname]
            if kind == "vec3":
                if "color" in uname.lower() or "bg" in uname.lower():
                    bindings.append((
                        bind_name,
                        ("expr", f"float(parent().par.{p_name}r.eval())"),
                        ("expr", f"float(parent().par.{p_name}g.eval())"),
                        ("expr", f"float(parent().par.{p_name}b.eval())"),
                        None,
                    ))
                else:
                    bindings.append((
                        bind_name,
                        ("expr", f"float(parent().par.{p_name}x.eval())"),
                        ("expr", f"float(parent().par.{p_name}y.eval())"),
                        ("expr", f"float(parent().par.{p_name}z.eval())"),
                        None,
                    ))
            else:
                bindings.append((bind_name, ("expr", f"float(parent().par.{p_name}.eval())"), None, None, None))
        elif uname in defs:
            val = defs[uname]
            if isinstance(val, (list, tuple)):
                vx = ("val", float(val[0])) if len(val) > 0 else None
                vy = ("val", float(val[1])) if len(val) > 1 else None
                vz = ("val", float(val[2])) if len(val) > 2 else None
                vw = ("val", float(val[3])) if len(val) > 3 else None
                bindings.append((bind_name, vx, vy, vz, vw))
            else:
                bindings.append((bind_name, ("val", float(val)), None, None, None))
        else:
            if utype == "vec3":
                bindings.append((bind_name, ("val", 0.0), ("val", 0.0), ("val", 1.0), None))
            else:
                bindings.append((bind_name, ("val", 0.0), None, None, None))

    # Detect if extracted_consts has a TARGET vec3 for camera orbiting
    const_target_par = None
    for ec in extracted_consts:
        if ec["type"] == "vec3" and ec["name"].upper() in ("TARGET", "CAM_TARGET", "LOOKAT"):
            const_target_par = "C" + re.sub(r"[^a-zA-Z0-9]", "", ec["name"]).lower()
            break

    # Also expose & bind shader-specific auto-extracted const parameters!
    for ec in extracted_consts:
        cname = ec["name"]
        td_cname = ec["td_name"]
        ctype = ec["type"]
        cval = ec["default"]
        p_name = "C" + re.sub(r"[^a-zA-Z0-9]", "", cname).lower()
        if p_name in seen_pnames:
            continue
        seen_pnames.add(p_name)
        if ctype == "float":
            p = upage.appendFloat(p_name, label=cname.replace("_", " ").title())[0]
            p.default = float(cval)
            p.val = float(cval)
            span = max(1.0, abs(float(cval)) * 3.0)
            p.min, p.max = -span, span
            p.normMin, p.normMax = (0.0 if float(cval) >= 0 else -span), span
            bindings.append((td_cname, ("expr", f"float(parent().par.{p_name}.eval())"), None, None, None))
        elif ctype == "vec2":
            p = upage.appendXY(p_name, label=cname.replace("_", " ").title())
            for idx_c, comp_par in enumerate(p):
                comp_par.default = float(cval[idx_c])
                comp_par.val = float(cval[idx_c])
            bindings.append((
                td_cname,
                ("expr", f"float(parent().par.{p_name}x.eval())"),
                ("expr", f"float(parent().par.{p_name}y.eval())"),
                None,
                None,
            ))
        elif ctype == "vec3":
            if "color" in cname.lower() or "tint" in cname.lower() or "albedo" in cname.lower():
                p = upage.appendRGB(p_name, label=cname.replace("_", " ").title())
                for idx_c, comp_par in enumerate(p):
                    comp_par.default = float(cval[idx_c])
                    comp_par.val = float(cval[idx_c])
                bindings.append((
                    td_cname,
                    ("expr", f"float(parent().par.{p_name}r.eval())"),
                    ("expr", f"float(parent().par.{p_name}g.eval())"),
                    ("expr", f"float(parent().par.{p_name}b.eval())"),
                    None,
                ))
            else:
                p = upage.appendXYZ(p_name, label=cname.replace("_", " ").title())
                for idx_c, comp_par in enumerate(p):
                    comp_par.default = float(cval[idx_c])
                    comp_par.val = float(cval[idx_c])
                # If this vec3 is a camera position (CAMERA, CAM_POS, EYE), wire interactive mouse orbit + zoom!
                if cname.upper() in ("CAMERA", "CAM_POS", "EYE", "CAM"):
                    tgt_expr = (
                        f"(float(parent().par.{const_target_par}x.eval()), float(parent().par.{const_target_par}y.eval()), float(parent().par.{const_target_par}z.eval()))"
                        if const_target_par else "(0.0, 0.0, 0.0)"
                    )
                    pos_expr = f"(float(parent().par.{p_name}x.eval()), float(parent().par.{p_name}y.eval()), float(parent().par.{p_name}z.eval()))"
                    up_axis = "z" if cname.upper() == "CAMERA" else "y"
                    bindings.append((
                        td_cname,
                        ("expr", f"op('/project1/glsl_studies_studio/engine/controller').module.gs.orbit_vec3({pos_expr}, {tgt_expr}, op('/project1/glsl_studies_studio').par.Camyaw.eval(), op('/project1/glsl_studies_studio').par.Campitch.eval(), op('/project1/glsl_studies_studio').par.Camzoom.eval(), 0, '{up_axis}')"),
                        ("expr", f"op('/project1/glsl_studies_studio/engine/controller').module.gs.orbit_vec3({pos_expr}, {tgt_expr}, op('/project1/glsl_studies_studio').par.Camyaw.eval(), op('/project1/glsl_studies_studio').par.Campitch.eval(), op('/project1/glsl_studies_studio').par.Camzoom.eval(), 1, '{up_axis}')"),
                        ("expr", f"op('/project1/glsl_studies_studio/engine/controller').module.gs.orbit_vec3({pos_expr}, {tgt_expr}, op('/project1/glsl_studies_studio').par.Camyaw.eval(), op('/project1/glsl_studies_studio').par.Campitch.eval(), op('/project1/glsl_studies_studio').par.Camzoom.eval(), 2, '{up_axis}')"),
                        None,
                    ))
                else:
                    bindings.append((
                        td_cname,
                        ("expr", f"float(parent().par.{p_name}x.eval())"),
                        ("expr", f"float(parent().par.{p_name}y.eval())"),
                        ("expr", f"float(parent().par.{p_name}z.eval())"),
                        None,
                    ))

    glsl_top.par.vec.sequence.numBlocks = len(bindings)
    for idx, (bname, x, y, z, w) in enumerate(bindings):
        getattr(glsl_top.par, f"vec{idx}name").val = bname
        for comp_char, spec in zip(("x", "y", "z", "w"), (x, y, z, w)):
            par = getattr(glsl_top.par, f"vec{idx}value{comp_char}")
            if spec is None:
                par.expr = ""
                par.val = 0.0
            elif spec[0] == "expr":
                par.expr = spec[1]
            else:
                par.expr = ""
                par.val = spec[1]

    # Update slot metadata
    if hasattr(slot_comp.par, "Shaderid"):
        slot_comp.par.Shaderid = meta["id"]
    if hasattr(slot_comp.par, "Shadertitle"):
        slot_comp.par.Shadertitle = meta["title"]
    if hasattr(slot_comp.par, "Shadergroup"):
        slot_comp.par.Shadergroup = meta["group"]
    if hasattr(slot_comp.par, "Credits"):
        slot_comp.par.Credits = f"gokayfem/glsl-studies ({meta['id']})"

    set_slot_active(slot_comp, activate)
    return True, meta["title"]


def set_slot_active(slot_comp, active: bool):
    """
    Optimize FPS & VRAM:
    When inactive, bypasses glslmultiTOP and collapses resolution to 2x2 so VRAM is freed
    and GPU cook time drops to 0.00ms.
    """
    glsl_top = slot_comp.op("glsl")
    hsv_top = slot_comp.op("hsv")
    lvl_top = slot_comp.op("lvl_post")
    out_top = slot_comp.op("out1")
    if not glsl_top:
        return

    if hasattr(slot_comp.par, "Active") and bool(slot_comp.par.Active.eval()) != bool(active):
        slot_comp.par.Active = bool(active)

    if active:
        base_w = int(slot_comp.par.Basewidth.eval()) if hasattr(slot_comp.par, "Basewidth") else 1280
        base_h = int(slot_comp.par.Baseheight.eval()) if hasattr(slot_comp.par, "Baseheight") else 720
        scale = float(slot_comp.par.Resscale.eval()) if hasattr(slot_comp.par, "Resscale") else 1.0
        w = max(64, int(round(base_w * scale)))
        h = max(64, int(round(base_h * scale)))

        glsl_top.par.outputresolution = "custom"
        glsl_top.par.resolutionw = w
        glsl_top.par.resolutionh = h
        glsl_top.bypass = False
        if hsv_top:
            hsv_top.bypass = False
        if lvl_top:
            lvl_top.bypass = False
        if out_top:
            out_top.bypass = False
        glsl_top.cook(force=True)
    else:
        glsl_top.bypass = True
        glsl_top.par.outputresolution = "custom"
        glsl_top.par.resolutionw = 2
        glsl_top.par.resolutionh = 2
        if hsv_top:
            hsv_top.bypass = True
        if lvl_top:
            lvl_top.bypass = True
        if out_top:
            out_top.bypass = True
        glsl_top.cook(force=True)
