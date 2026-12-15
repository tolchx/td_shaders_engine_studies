"""
Batch-render 256x144 .jpg offline thumbnails for all 348 Shader Skills showcases
into C:/Users/Tolch/Documents/AI_Code/glsl_studies/td_engine/showcase_thumbs/.
Run inside TouchDesigner.
"""
import sys
import time
from td import *

from pathlib import Path
TD_ENGINE_DIR = str(Path(__file__).resolve().parent)
if TD_ENGINE_DIR not in sys.path:
    sys.path.insert(0, TD_ENGINE_DIR)
import td_glsl_studies as gs


def run_batch(overwrite=False):
    gs.SHOWCASE_THUMBS_DIR.mkdir(parents=True, exist_ok=True)
    showcases = [it for it in gs.load_catalog() if it["category"] == "showcase"]

    tmp = op("/project1").op("_thumb_gen")
    if tmp:
        tmp.destroy()
    tmp = op("/project1").create(baseCOMP, "_thumb_gen")
    dat = tmp.create(textDAT, "frag")
    tg = tmp.create(glslmultiTOP, "glsl")
    tg.par.pixeldat = dat
    tg.par.outputresolution = "custom"
    tg.par.resolutionw = 256
    tg.par.resolutionh = 144
    tg.par.vec.sequence.numBlocks = 6
    tg.par.vec0name = "iTime"
    tg.par.vec0valuex = 1.5
    tg.par.vec1name = "iResolution"
    tg.par.vec1valuex = 256.0
    tg.par.vec1valuey = 144.0
    tg.par.vec1valuez = 1.0
    tg.par.vec2name = "iTimeDelta"
    tg.par.vec2valuex = 0.0166
    tg.par.vec3name = "iFrameRate"
    tg.par.vec3valuex = 60.0
    tg.par.vec4name = "iFrame_td"
    tg.par.vec4valuex = 90.0
    tg.par.vec5name = "iDate"
    tg.par.vec5valuex = 2026.0

    t0 = time.time()
    ok_cnt = 0
    err_cnt = 0
    for item in showcases:
        out_jpg = gs.SHOWCASE_THUMBS_DIR / (item["id"].replace("/", "__") + ".jpg")
        if out_jpg.is_file() and not overwrite:
            ok_cnt += 1
            continue
        raw = (gs.REPO_ROOT / item["live"]).read_text(encoding="utf-8", errors="ignore")
        td_src, _, _ = gs.transpile_to_td(raw, "showcase", extract_consts=False)
        dat.text = td_src
        tg.cook(force=True)
        if not tg.errors():
            tg.save(str(out_jpg), asynchronous=False)
            ok_cnt += 1
        else:
            err_cnt += 1

    tmp.destroy()
    dt = time.time() - t0
    print(f"Showcase thumbnails: {ok_cnt}/{len(showcases)} OK, {err_cnt} errors in {dt:.1f}s")
    return ok_cnt, err_cnt
