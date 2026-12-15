"""
Builds /project1/glsl_studies_studio in TouchDesigner:
- ProSlate Obsidian + Electric Cyan DAW-grade dark UI (custom textCOMP pill buttons,
  GPU-shaded GLSL glowing mix faders, hover states, 1px hairline borders, crisp padding)
- Paginated 1,001-shader browser with .jpg previews, group filter, live search & Favorites
- Preview slot + 4 Scene Slots with Power LED, Mix GLSL Fader, quick Blend cycle, Speed, Color & Post
- Interactive Mouse Camera Orbit + Wheel Zoom
- Live Bar: Presets P1..P6 with crossfade, Audio/LFO rack, OSC :9000, Out Window, Spout, NDI, REC MP4
- FPS & VRAM Optimization: Auto-bypass + 2x2 VRAM collapse + Adaptive Auto-FPS guard
"""
import sys
from pathlib import Path
from td import *

TD_ENGINE_DIR = str(Path(__file__).resolve().parent)
if TD_ENGINE_DIR not in sys.path:
    sys.path.insert(0, TD_ENGINE_DIR)

import td_glsl_studies as gs


# ProSlate Obsidian & Electric Cyan Design Tokens
PALETTE = {
    "canvas_deep":      (0.020, 0.023, 0.029, 1.0),
    "panel_bg":         (0.034, 0.038, 0.047, 1.0),
    "panel_surface":    (0.049, 0.055, 0.068, 1.0),
    "panel_header":     (0.042, 0.048, 0.059, 1.0),
    "panel_elevated":   (0.070, 0.079, 0.096, 1.0),
    "panel_hover":      (0.105, 0.120, 0.145, 1.0),

    "border_subtle":    (0.115, 0.130, 0.158, 0.85),
    "border_strong":    (0.175, 0.198, 0.238, 0.95),
    "border_hover":     (0.240, 0.450, 0.540, 1.0),
    "accent_cyan":      (0.000, 0.800, 0.910, 1.0),
    "accent_fill":      (0.075, 0.275, 0.345, 1.0),
    "accent_fill_roll": (0.105, 0.355, 0.445, 1.0),
    "accent_primary":   (0.085, 0.315, 0.400, 1.0),

    "green_fill":       (0.065, 0.310, 0.210, 1.0),
    "green_border":     (0.180, 0.820, 0.520, 1.0),
    "gold_fill":        (0.360, 0.265, 0.055, 1.0),
    "gold_border":      (0.950, 0.750, 0.180, 1.0),
    "red_fill":         (0.380, 0.085, 0.095, 1.0),
    "red_border":       (0.920, 0.240, 0.260, 1.0),

    "text_bright":      (0.940, 0.960, 0.985, 1.0),
    "text_mid":         (0.680, 0.720, 0.780, 1.0),
    "text_dim":         (0.410, 0.450, 0.515, 1.0),
}

FADER_GLSL = """
uniform float uVal;
uniform float uHover;
uniform float uActive;
layout(location = 0) out vec4 fragColor;

void main() {
    vec2 uv = vUV.st;
    // Deep recessed track
    vec3 track = vec3(0.026, 0.030, 0.038);
    // Subtle quarter tick lines
    float tick = 0.0;
    for (int i = 1; i <= 3; i++) {
        float tx = float(i) * 0.25;
        tick += smoothstep(0.008, 0.0, abs(uv.x - tx)) * step(abs(uv.y - 0.5), 0.26) * 0.06;
    }
    vec3 col = track + vec3(tick);

    // Fill bar from 0..uVal
    float inFill = step(uv.x, uVal);
    vec3 fillLo = uActive > 0.5 ? vec3(0.045, 0.200, 0.270) : vec3(0.10, 0.12, 0.15);
    vec3 fillHi = uActive > 0.5 ? vec3(0.000, 0.720, 0.850) : vec3(0.22, 0.26, 0.31);
    float grad = clamp(uv.x / max(uVal, 0.001), 0.0, 1.0);
    vec3 barCol = mix(fillLo, fillHi, pow(grad, 1.4));
    // Vertical inner sheen
    barCol *= 0.85 + 0.25 * (1.0 - abs(uv.y - 0.5) * 1.6);
    col = mix(col, barCol, inFill);

    // Crisp thumb line at uVal
    float thumbDist = abs(uv.x - uVal);
    float thumb = smoothstep(0.016, 0.004, thumbDist);
    vec3 thumbCol = uActive > 0.5 ? vec3(0.92, 0.98, 1.0) : vec3(0.55, 0.60, 0.68);
    col = mix(col, thumbCol, thumb * 0.95);

    // Hover brightening
    col += vec3(0.035, 0.055, 0.070) * uHover;

    // Crisp 1px top/bottom bevel highlight
    float edge = step(uv.y, 0.06) + step(0.94, uv.y) + step(uv.x, 0.007) + step(0.993, uv.x);
    vec3 bCol = mix(vec3(0.13, 0.15, 0.19), vec3(0.00, 0.78, 0.90), uHover * 0.7 + uActive * 0.25);
    col = mix(col, bCol, clamp(edge, 0.0, 1.0));

    fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
"""


def set_bg_border(comp, bg_key="panel_bg", border_key="border_subtle", border_px=1):
    bg = PALETTE[bg_key]
    bd = PALETTE[border_key]
    comp.par.bgcolorr, comp.par.bgcolorg, comp.par.bgcolorb, comp.par.bgalpha = bg
    comp.par.borderar, comp.par.borderag, comp.par.borderab, comp.par.borderaalpha = bd
    comp.par.leftborder = comp.par.rightborder = comp.par.topborder = comp.par.bottomborder = border_px


def set_margins(comp, l=0, r=0, t=0, b=0, spacing=0):
    comp.par.marginl = l
    comp.par.marginr = r
    comp.par.margint = t
    comp.par.marginb = b
    comp.par.spacing = spacing


def make_divider(parent, name, h=20, order=0.0):
    d = parent.create(containerCOMP, name)
    d.par.w = 1
    d.par.h = h
    d.par.alignorder = order
    c = PALETTE["border_strong"]
    d.par.bgcolorr, d.par.bgcolorg, d.par.bgcolorb, d.par.bgalpha = c
    d.par.leftborder = d.par.rightborder = d.par.topborder = d.par.bottomborder = 0
    return d


def make_label(parent, name, text, w=120, h=24, font_size=11, color_key="text_mid",
               bg_key=None, align_x="left", bold=False, order=0.0, stretch_w=False, pad_l=0):
    lbl = parent.create(textCOMP, name)
    lbl.par.text = text
    lbl.par.font = "Bahnschrift"
    lbl.par.fontsize = font_size
    lbl.par.bold = bold
    lbl.par.alignx = align_x
    lbl.par.aligny = "center"
    if pad_l:
        lbl.par.textpaddingl = pad_l
    c = PALETTE[color_key]
    lbl.par.fontcolorr, lbl.par.fontcolorg, lbl.par.fontcolorb, lbl.par.fontalpha = c
    if bg_key:
        bg = PALETTE[bg_key]
        lbl.par.bgcolorr, lbl.par.bgcolorg, lbl.par.bgcolorb, lbl.par.bgalpha = bg
    else:
        lbl.par.bgalpha = 0.0
    lbl.par.w = w
    lbl.par.h = h
    lbl.par.alignorder = order
    if stretch_w:
        lbl.par.hmode = "fill"
    return lbl


def make_pro_button(parent, name, label, w=86, h=26, order=0.0, toggle=False, val=0,
                    style="default", font_size=10, bold=True, active_expr=None):
    """
    Sleek ProSlate dark-mode GPU textCOMP button with instant hover glow,
    crisp 1px colored borders, and zero legacy TouchDesigner gray textures.
    Styles: 'default', 'primary', 'green', 'gold', 'red'
    """
    btn = parent.create(textCOMP, name)
    btn.par.text = label
    btn.par.font = "Bahnschrift"
    btn.par.fontsize = font_size
    btn.par.bold = bold
    btn.par.alignx = "center"
    btn.par.aligny = "center"
    btn.par.w = w
    btn.par.h = h
    btn.par.alignorder = order

    if toggle:
        pg = btn.appendCustomPage("Btn")
        p_st = pg.appendToggle("State", label="State")[0]
        p_st.default = bool(val)
        p_st.val = bool(val)

    # Style color map
    styles = {
        "default": (PALETTE["panel_elevated"], PALETTE["panel_hover"], PALETTE["accent_fill"], PALETTE["accent_fill_roll"],
                    PALETTE["border_subtle"], PALETTE["border_hover"], PALETTE["accent_cyan"],
                    PALETTE["text_mid"], PALETTE["text_bright"]),
        "primary": (PALETTE["accent_primary"], PALETTE["accent_fill_roll"], PALETTE["accent_fill"], PALETTE["accent_fill_roll"],
                    PALETTE["border_hover"], PALETTE["accent_cyan"], PALETTE["accent_cyan"],
                    PALETTE["text_bright"], PALETTE["text_bright"]),
        "green":   (PALETTE["panel_elevated"], PALETTE["panel_hover"], PALETTE["green_fill"], PALETTE["green_fill"],
                    PALETTE["border_subtle"], PALETTE["border_hover"], PALETTE["green_border"],
                    PALETTE["text_dim"], PALETTE["green_border"]),
        "gold":    (PALETTE["panel_elevated"], PALETTE["panel_hover"], PALETTE["gold_fill"], PALETTE["gold_fill"],
                    PALETTE["border_subtle"], PALETTE["gold_border"], PALETTE["gold_border"],
                    PALETTE["text_mid"], PALETTE["gold_border"]),
        "red":     (PALETTE["red_fill"], PALETTE["red_border"], PALETTE["red_fill"], PALETTE["red_border"],
                    PALETTE["red_border"], PALETTE["red_border"], PALETTE["red_border"],
                    PALETTE["text_bright"], PALETTE["text_bright"]),
        "rec":     (PALETTE["panel_elevated"], PALETTE["red_fill"], PALETTE["red_border"], PALETTE["red_border"],
                    PALETTE["red_border"], PALETTE["red_border"], PALETTE["red_border"],
                    PALETTE["red_border"], PALETTE["text_bright"]),
    }
    bg_off, bg_off_h, bg_on, bg_on_h, bd_off, bd_off_h, bd_on, tx_off, tx_on = styles.get(style, styles["default"])

    if active_expr:
        cond = f"({active_expr})"
    elif toggle:
        cond = "bool(me.par.State.eval())"
    else:
        cond = "bool(me.panel.select)"

    # Dynamic hover + active expressions (pure GPU panel uniforms, zero TOP recook)
    for idx, ch in enumerate(("r", "g", "b")):
        getattr(btn.par, f"bgcolor{ch}").expr = (
            f"({bg_on_h[idx]} if me.panel.rollover else {bg_on[idx]}) if {cond} "
            f"else ({bg_off_h[idx]} if me.panel.rollover else {bg_off[idx]})"
        )
        getattr(btn.par, f"bordera{ch}").expr = (
            f"{bd_on[idx]} if {cond} else ({bd_off_h[idx]} if me.panel.rollover else {bd_off[idx]})"
        )
        getattr(btn.par, f"fontcolor{ch}").expr = (
            f"{tx_on[idx]} if ({cond} or me.panel.rollover) else {tx_off[idx]}"
        )
    btn.par.bgalpha = 1.0
    btn.par.borderaalpha = 0.95
    btn.par.fontalpha = 1.0
    btn.par.leftborder = btn.par.rightborder = btn.par.topborder = btn.par.bottomborder = 1
    return btn


def build_shader_slot(parent, name, slot_index, is_preview=False):
    slot = parent.create(baseCOMP, name)
    slot.nodeX = -300 + slot_index * 220
    slot.nodeY = -200 if not is_preview else 50

    page = slot.appendCustomPage("GLSL Study")
    p_act = page.appendToggle("Active", label="Active (Power)")[0]
    p_act.default = True if is_preview else False
    p_act.val = True if is_preview else False

    p_sid = page.appendStr("Shaderid", label="Shader ID")[0]
    p_sid.readOnly = True
    p_title = page.appendStr("Shadertitle", label="Title")[0]
    p_title.readOnly = True
    p_grp = page.appendStr("Shadergroup", label="Group")[0]
    p_grp.readOnly = True
    p_cred = page.appendStr("Credits", label="Credits")[0]
    p_cred.readOnly = True

    p_bw = page.appendInt("Basewidth", label="Base Width")[0]
    p_bw.default = 1280
    p_bw.val = 1280
    p_bh = page.appendInt("Baseheight", label="Base Height")[0]
    p_bh.default = 720
    p_bh.val = 720

    p_rs = page.appendFloat("Resscale", label="Resolution Scale")[0]
    p_rs.default = 0.5 if is_preview else 1.0
    p_rs.val = 0.5 if is_preview else 1.0
    p_rs.min, p_rs.max = 0.25, 1.0
    p_rs.normMin, p_rs.normMax = 0.25, 1.0

    p_spd = page.appendFloat("Speed", label="Speed")[0]
    p_spd.default = 1.0
    p_spd.val = 1.0
    p_spd.min, p_spd.max = 0.0, 3.0
    p_spd.normMin, p_spd.normMax = 0.0, 3.0

    p_tval = page.appendFloat("Timeval", label="Time Value")[0]
    p_tval.expr = "(absTime.seconds * me.par.Speed) if me.par.Active else 0.0"

    if not is_preview:
        p_mix = page.appendFloat("Mix", label="Scene Mix")[0]
        p_mix.default = 0.0
        p_mix.val = 0.0
        p_mix.min, p_mix.max = 0.0, 1.0
        p_mix.normMin, p_mix.normMax = 0.0, 1.0

        p_blend = page.appendMenu("Blendmode", label="Blend Mode")[0]
        p_blend.menuNames = ["over", "add", "screen", "multiply", "difference"]
        p_blend.menuLabels = ["Over", "Add", "Screen", "Multiply", "Difference"]
        p_blend.default = "over"
        p_blend.val = "over"

    # Color & Post page (available on 100% of shaders)
    cpage = slot.appendCustomPage("Color & Post")
    for pname, plabel, dval, mn, mx in [
        ("Hueoffset", "Hue Shift", 0.0, -180.0, 180.0),
        ("Saturation", "Saturation", 1.0, 0.0, 2.0),
        ("Contrast", "Contrast", 1.0, 0.0, 2.0),
        ("Gamma", "Gamma", 1.0, 0.2, 3.0),
        ("Brightness", "Brightness", 1.0, 0.0, 2.0),
    ]:
        p = cpage.appendFloat(pname, label=plabel)[0]
        p.default = dval
        p.val = dval
        p.min, p.max = mn, mx
        p.normMin, p.normMax = mn, mx

    # Dynamic Uniforms page (rebuilt per shader in apply_shader_to_slot)
    slot.appendCustomPage("Uniforms")

    frag_dat = slot.create(textDAT, "frag_dat")
    frag_dat.nodeX = -200
    frag_dat.nodeY = 100

    glsl = slot.create(glslmultiTOP, "glsl")
    glsl.par.pixeldat = frag_dat
    glsl.par.outputresolution = "custom"
    glsl.par.resolutionw = 640 if is_preview else 2
    glsl.par.resolutionh = 360 if is_preview else 2
    glsl.bypass = False if is_preview else True
    glsl.nodeX = 0
    glsl.nodeY = 0

    hsv = slot.create(hsvadjustTOP, "hsv")
    hsv.par.hueoffset.expr = "parent().par.Hueoffset.eval()"
    hsv.par.saturationmult.expr = "parent().par.Saturation.eval()"
    hsv.bypass = False if is_preview else True
    hsv.inputConnectors[0].connect(glsl)
    hsv.nodeX = 160
    hsv.nodeY = 0

    lvl_post = slot.create(levelTOP, "lvl_post")
    lvl_post.par.contrast.expr = "parent().par.Contrast.eval()"
    lvl_post.par.gamma1.expr = "parent().par.Gamma.eval()"
    lvl_post.par.brightness1.expr = "parent().par.Brightness.eval()"
    lvl_post.bypass = False if is_preview else True
    lvl_post.inputConnectors[0].connect(hsv)
    lvl_post.nodeX = 320
    lvl_post.nodeY = 0

    out1 = slot.create(outTOP, "out1")
    out1.inputConnectors[0].connect(lvl_post)
    out1.bypass = False if is_preview else True
    out1.nodeX = 480
    out1.nodeY = 0

    pe_pars = slot.create(parameterexecuteDAT, "pe_slot_pars")
    pe_pars.par.op = slot.path
    pe_pars.par.pars = "Active Resscale Basewidth Baseheight Mix Blendmode"
    pe_pars.par.valuechange = True
    pe_pars.nodeX = 0
    pe_pars.nodeY = -160
    pe_pars.text = (
        f"def onValueChange(par, prev):\n"
        f"    ctrl_op = op('/project1/glsl_studies_studio/engine/controller')\n"
        f"    if not ctrl_op: return\n"
        f"    m = ctrl_op.module\n"
        f"    if getattr(m, '_IN_SYNC', False): return\n"
        f"    m._IN_SYNC = True\n"
        f"    try:\n"
        f"        sl = op('{slot.path}')\n"
        f"        if par.name == 'Active':\n"
        f"            m.gs.set_slot_active(sl, bool(par.eval()))\n"
        f"        elif par.name in ('Resscale', 'Basewidth', 'Baseheight'):\n"
        f"            if sl.par.Active.eval():\n"
        f"                m.gs.set_slot_active(sl, True)\n"
        f"        elif par.name == 'Mix' and {not is_preview}:\n"
        f"            m.set_slot_mix({slot_index}, float(par.eval()))\n"
        f"        if {not is_preview}:\n"
        f"            m.sync_mixer_bypass({slot_index})\n"
        f"            m.update_slot_ui({slot_index})\n"
        f"    finally:\n"
        f"        m._IN_SYNC = False\n"
    )

    return slot


def build():
    p1 = op("/project1")
    existing = p1.op("glsl_studies_studio")
    if existing:
        existing.destroy()

    # Main Studio Container (1660 x 860)
    studio = p1.create(containerCOMP, "glsl_studies_studio")
    studio.nodeX = 400
    studio.nodeY = 200
    studio.par.w = 1660
    studio.par.h = 860
    studio.par.align = "verttb"
    set_bg_border(studio, "canvas_deep", "border_subtle", border_px=1)

    # Studio Custom Parameters
    spage = studio.appendCustomPage("Studio")
    spage.appendInt("Page", label="Browser Page")[0].val = 0
    spage.appendStr("Group", label="Active Group")[0].val = "ALL"
    spage.appendStr("Query", label="Search Query")[0].val = ""
    spage.appendInt("Selectedslot", label="Selected Scene Slot (1-4)")[0].val = 1
    p_ao = spage.appendToggle("Autooff", label="Auto-Off Unused Shaders (Mix==0)")[0]
    p_ao.default = p_ao.val = True
    p_af = spage.appendToggle("Autofps", label="Adaptive Auto-FPS Scaling (<42 FPS)")[0]
    p_af.default = p_af.val = True
    p_grs = spage.appendFloat("Globalresscale", label="Global Res Scale")[0]
    p_grs.default = p_grs.val = 0.5
    p_mon = spage.appendMenu("Monitormode", label="Monitor Source")[0]
    p_mon.menuNames = ["preview", "mix"]
    p_mon.menuLabels = ["Preview Audition", "Scene Mix Output"]
    p_mon.default = p_mon.val = "preview"
    spage.appendStr("Previewid", label="Preview Shader ID")[0].val = "mechanical/01"
    p_ap = spage.appendInt("Activepreset", label="Active Preset (1-6)")[0]
    p_ap.default = p_ap.val = 1
    p_xf = spage.appendFloat("Crossfadesec", label="Preset Crossfade (s)")[0]
    p_xf.default = p_xf.val = 1.0

    # Interactive Camera / Mouse state
    spage.appendFloat("Mouseu", label="Mouse U")[0].val = 0.5
    spage.appendFloat("Mousev", label="Mouse V")[0].val = 0.5
    spage.appendFloat("Clicku", label="Click U")[0].val = 0.5
    spage.appendFloat("Clickv", label="Click V")[0].val = 0.5
    spage.appendToggle("Mousedown", label="Mouse Down")[0].val = False
    spage.appendFloat("Camyaw", label="Camera Yaw (rad)")[0].val = 0.0
    spage.appendFloat("Campitch", label="Camera Pitch (rad)")[0].val = 0.0
    p_cz = spage.appendFloat("Camzoom", label="Camera Zoom")[0]
    p_cz.default = p_cz.val = 1.0

    # ------------------------------------------------------------------
    # ENGINE SUBSYSTEM (/project1/glsl_studies_studio/engine)
    # ------------------------------------------------------------------
    engine = studio.create(baseCOMP, "engine")
    engine.nodeX = -300
    engine.nodeY = -300

    # Shared GLSL Fader Shader DAT
    fader_dat = engine.create(textDAT, "fader_glsl")
    fader_dat.text = FADER_GLSL
    fader_dat.nodeX = -420
    fader_dat.nodeY = -500

    slot_preview = build_shader_slot(engine, "slot_preview", 0, is_preview=True)
    scene_slots = [build_shader_slot(engine, f"scene_{i}", i, is_preview=False) for i in range(1, 5)]

    bg_black = engine.create(constantTOP, "bg_black")
    bg_black.par.colorr = bg_black.par.colorg = bg_black.par.colorb = 0.0
    bg_black.par.alpha = 1.0
    bg_black.par.outputresolution = "custom"
    bg_black.par.resolutionw = 1280
    bg_black.par.resolutionh = 720
    bg_black.nodeX = -200
    bg_black.nodeY = -500

    prev_top = bg_black
    for i, sl in enumerate(scene_slots, start=1):
        lvl = engine.create(levelTOP, f"lvl_{i}")
        lvl.par.opacity.expr = f"op('{sl.path}').par.Mix.eval() if op('{sl.path}').par.Active.eval() else 0.0"
        lvl.bypass = True
        lvl.inputConnectors[0].connect(sl.op("out1"))
        lvl.nodeX = -200 + i * 220
        lvl.nodeY = -350

        comp = engine.create(compositeTOP, f"comp_{i}")
        comp.par.operand.expr = f"op('{sl.path}').par.Blendmode.eval()"
        comp.par.swaporder = True
        comp.bypass = True
        comp.inputConnectors[0].connect(prev_top)
        comp.inputConnectors[1].connect(lvl)
        comp.nodeX = -200 + i * 220
        comp.nodeY = -500
        prev_top = comp

    out_mix = engine.create(outTOP, "out_mix")
    out_mix.inputConnectors[0].connect(prev_top)
    out_mix.nodeX = 950
    out_mix.nodeY = -500

    mon_switch = engine.create(switchTOP, "mon_switch")
    mon_switch.par.index.expr = "0 if parent(2).par.Monitormode.eval() == 'preview' else 1"
    mon_switch.inputConnectors[0].connect(slot_preview.op("out1"))
    mon_switch.inputConnectors[1].connect(out_mix)
    mon_switch.nodeX = 950
    mon_switch.nodeY = -200

    out_mon = engine.create(outTOP, "out_mon")
    out_mon.inputConnectors[0].connect(mon_switch)
    out_mon.nodeX = 1150
    out_mon.nodeY = -200

    studio_out = studio.create(outTOP, "out1")
    studio_out.inputConnectors[0].connect(out_mix)
    studio_out.nodeX = 200
    studio_out.nodeY = -300

    # Pro Live Outputs: Window, Spout, NDI, REC
    win_out = engine.create(windowCOMP, "window_out")
    win_out.par.winop = out_mix.path
    win_out.par.borders = False
    win_out.par.size = "fill"
    win_out.nodeX = 1150
    win_out.nodeY = -420

    spout_out = engine.create(syphonspoutoutTOP, "spout_out")
    spout_out.par.sendername = "TD_GLSL_Studies"
    spout_out.bypass = True
    spout_out.inputConnectors[0].connect(out_mix)
    spout_out.nodeX = 1150
    spout_out.nodeY = -520

    ndi_out = engine.create(ndioutTOP, "ndi_out")
    ndi_out.par.name = "TD_GLSL_Studies"
    ndi_out.bypass = True
    ndi_out.inputConnectors[0].connect(out_mix)
    ndi_out.nodeX = 1150
    ndi_out.nodeY = -620

    rec_out = engine.create(moviefileoutTOP, "rec_out")
    rec_out.par.record = False
    rec_out.bypass = True
    rec_out.inputConnectors[0].connect(out_mix)
    rec_out.nodeX = 1150
    rec_out.nodeY = -720

    # Audio-Reactivity + LFO Rack
    mod_comp = engine.create(baseCOMP, "audio_mod")
    mod_comp.nodeX = 500
    mod_comp.nodeY = -650
    mpage = mod_comp.appendCustomPage("Modulator")
    mpage.appendToggle("Audioactive", label="Audio In Active")[0].val = False
    mpage.appendToggle("Lfoactive", label="LFO Active")[0].val = False
    p_lfreq = mpage.appendFloat("Lfofreq", label="LFO Frequency (Hz)")[0]
    p_lfreq.default = p_lfreq.val = 0.25
    p_mamt = mpage.appendFloat("Modamount", label="Modulation Amount")[0]
    p_mamt.default = p_mamt.val = 0.5
    p_mtgt = mpage.appendMenu("Modtarget", label="Mod Target")[0]
    p_mtgt.menuNames = ["camyaw", "hue", "speed", "uopen"]
    p_mtgt.menuLabels = ["Camera Orbit (Yaw)", "Hue Shift", "Shader Speed", "Cutaway (uOpen)"]
    p_mtgt.val = "camyaw"

    ain = mod_comp.create(audiodeviceinCHOP, "audio_in")
    ain.par.active = False
    ain.bypass = True
    anlz = mod_comp.create(analyzeCHOP, "analyze1")
    anlz.par.function = "rms"
    anlz.bypass = True
    anlz.inputConnectors[0].connect(ain)
    null_aud = mod_comp.create(nullCHOP, "null_audio")
    null_aud.inputConnectors[0].connect(anlz)

    lfo = mod_comp.create(lfoCHOP, "lfo1")
    lfo.par.frequency.expr = "parent().par.Lfofreq.eval()"
    lfo.bypass = True
    null_lfo = mod_comp.create(nullCHOP, "null_lfo")
    null_lfo.inputConnectors[0].connect(lfo)

    mod_exec = mod_comp.create(executeDAT, "mod_exec")
    mod_exec.par.framestart = True
    mod_exec.text = f"""def onFrameStart(frame):
    mc = op('{mod_comp.path}')
    if not mc: return
    a_on = bool(mc.par.Audioactive.eval())
    l_on = bool(mc.par.Lfoactive.eval())
    if not a_on and not l_on:
        return
    val = 0.0
    if a_on:
        na = mc.op('null_audio')
        if na and na.numChans > 0:
            val += float(na[0].eval()) * 3.0
    if l_on:
        nl = mc.op('null_lfo')
        if nl and nl.numChans > 0:
            val += float(nl[0].eval())
    amt = float(mc.par.Modamount.eval())
    tgt = mc.par.Modtarget.eval()
    s = op('{studio.path}')
    sp = s.op('engine/slot_preview')
    if tgt == 'camyaw':
        s.par.Camyaw = float(s.par.Camyaw.eval()) + val * amt * 0.04
    elif tgt == 'hue' and sp:
        sp.par.Hueoffset = ((val * amt * 180.0) % 360.0) - 180.0
    elif tgt == 'speed' and sp:
        sp.par.Speed = max(0.0, min(3.0, 1.0 + val * amt))
    elif tgt == 'uopen' and sp and hasattr(sp.par, 'Uuopen'):
        sp.par.Uuopen = max(0.0, min(1.0, 0.5 + val * amt * 0.5))
"""

    # OSC Bridge (:9000)
    osc_in = engine.create(oscinCHOP, "osc_in")
    osc_in.par.port = 9000
    osc_in.par.active = False
    osc_in.bypass = True
    osc_in.nodeX = 720
    osc_in.nodeY = -650

    osc_exec = engine.create(chopexecuteDAT, "osc_exec")
    osc_exec.par.chop = osc_in.path
    osc_exec.par.valuechange = True
    osc_exec.nodeX = 900
    osc_exec.nodeY = -650
    osc_exec.text = f"""def onValueChange(channel, sampleIndex, val, prev):
    ctrl = op('{engine.path}/controller').module
    s = op('{studio.path}')
    n = channel.name.lower().lstrip('/')
    if n in ('mix1', 'mix2', 'mix3', 'mix4'):
        ctrl.set_slot_mix(int(n[-1]), float(val))
    elif n in ('pwr1', 'pwr2', 'pwr3', 'pwr4'):
        ctrl.toggle_slot_power(int(n[-1]), float(val) > 0.5)
    elif n == 'resscale':
        ctrl.set_global_resscale(max(0.25, min(1.0, float(val))))
    elif n == 'camyaw':
        s.par.Camyaw = float(val)
    elif n == 'camzoom':
        s.par.Camzoom = max(0.2, min(4.0, float(val)))
    elif n == 'preset' and int(val) >= 1:
        ctrl.recall_preset(int(val))
"""

    # Preset Crossfade Engine
    xfade_exec = engine.create(executeDAT, "xfade_exec")
    xfade_exec.par.framestart = True
    xfade_exec.nodeX = 320
    xfade_exec.nodeY = -780
    xfade_exec.text = f"""_ACTIVE_FADE = None

def start_fade(targets, duration_sec):
    global _ACTIVE_FADE
    eng = op('{engine.path}')
    starts = {{}}
    for idx, tgt_mix in targets.items():
        sl = eng.op(f'scene_{{idx}}')
        starts[idx] = float(sl.par.Mix.eval()) if sl else 0.0
    _ACTIVE_FADE = {{'starts': starts, 'targets': targets, 't0': absTime.seconds, 'dur': max(0.05, float(duration_sec))}}

def onFrameStart(frame):
    global _ACTIVE_FADE
    if not _ACTIVE_FADE:
        return
    ctrl = op('{engine.path}/controller').module
    elapsed = absTime.seconds - _ACTIVE_FADE['t0']
    alpha = min(1.0, elapsed / _ACTIVE_FADE['dur'])
    for idx, tgt_mix in _ACTIVE_FADE['targets'].items():
        st = _ACTIVE_FADE['starts'][idx]
        cur = st + (tgt_mix - st) * alpha
        ctrl.set_slot_mix(idx, cur)
        ctrl.update_slot_ui(idx)
    if alpha >= 1.0:
        _ACTIVE_FADE = None
"""

    # Telemetry Perform CHOP + Auto-FPS Guard
    perf = engine.create(performCHOP, "perf1")
    perf.par.msec = True
    perf.par.gpumemused = True
    perf.par.totalgpumem = True
    perf.nodeX = -200
    perf.nodeY = -650
    null_perf = engine.create(nullCHOP, "null_perf")
    null_perf.inputConnectors[0].connect(perf)
    null_perf.nodeX = 0
    null_perf.nodeY = -650

    autofps_dat = engine.create(executeDAT, "auto_fps_exec")
    autofps_dat.par.framestart = True
    autofps_dat.nodeX = 160
    autofps_dat.nodeY = -650
    autofps_dat.text = f"""_low_streak = 0
_STEPS = [1.0, 0.75, 0.5, 0.35, 0.25]

def onFrameStart(frame):
    global _low_streak
    if frame % 30 != 0:
        return
    s = op('{studio.path}')
    if not s or not s.par.Autofps.eval():
        _low_streak = 0
        return
    np = op('{null_perf.path}')
    if not np:
        return
    fps = float(np['fps'].eval())
    if fps < 42.0:
        _low_streak += 1
        if _low_streak >= 2:
            _low_streak = 0
            eng = s.op('engine')
            ctrl = eng.op('controller').module
            changed = False
            min_scale = 1.0
            for name in ['slot_preview', 'scene_1', 'scene_2', 'scene_3', 'scene_4']:
                sl = eng.op(name)
                if sl and sl.par.Active.eval():
                    cur = float(sl.par.Resscale.eval())
                    nxt = next((st for st in _STEPS if st < cur - 0.02), 0.25)
                    if nxt < cur - 0.01:
                        sl.par.Resscale = nxt
                        ctrl.gs.set_slot_active(sl, True)
                        changed = True
                        min_scale = min(min_scale, nxt)
            if changed:
                s.par.Globalresscale = min_scale
    else:
        _low_streak = 0
"""

    # ------------------------------------------------------------------
    # CONTROLLER SCRIPT (DAT)
    # ------------------------------------------------------------------
    ctrl_dat = engine.create(textDAT, "controller")
    ctrl_dat.nodeX = 300
    ctrl_dat.nodeY = -650
    ctrl_dat.text = '''import sys, datetime
from pathlib import Path
TD_ENGINE_DIR = str(Path(project.folder) / "td_engine")
if TD_ENGINE_DIR not in sys.path:
    sys.path.insert(0, TD_ENGINE_DIR)
import td_glsl_studies as gs

STUDIO = op('/project1/glsl_studies_studio')
ENGINE = STUDIO.op('engine')
CARDS_PER_PAGE = 12
_IN_SYNC = False
BLEND_ORDER = ["over", "add", "screen", "multiply", "difference"]
BLEND_SHORT = {"over": "OVER", "add": "ADD", "screen": "SCRN", "multiply": "MULT", "difference": "DIFF"}

def refresh_browser():
    grp = STUDIO.par.Group.eval()
    qry = STUDIO.par.Query.eval()
    page = int(STUDIO.par.Page.eval())
    matches = gs.filter_catalog(grp, qry)
    total = len(matches)
    max_page = max(0, (total - 1) // CARDS_PER_PAGE)
    if page > max_page:
        page = max_page
        STUDIO.par.Page = page
    if page < 0:
        page = 0
        STUDIO.par.Page = 0

    start = page * CARDS_PER_PAGE
    slice_items = matches[start:start + CARDS_PER_PAGE]

    lbl_cnt = STUDIO.op('ui_main/ui_browser/browser_footer/lbl_count')
    if lbl_cnt:
        lbl_cnt.par.text = f"{total:,} SHADERS   ·   PAGE {page + 1} / {max_page + 1}"

    grid = STUDIO.op('ui_main/ui_browser/browser_grid')
    for idx in range(CARDS_PER_PAGE):
        card = grid.op(f'card_{idx}')
        if not card:
            continue
        if idx < len(slice_items):
            item = slice_items[idx]
            card.par.display = True
            card.par.Shaderid = item['id']
            prefix = "★ " if gs.is_favorite(item['id']) else ""
            card.op('cap_box/lbl_title').par.text = prefix + item['title']
            card.op('cap_box/lbl_id').par.text = item['id']
            img = card.op('thumb_img')
            thumb_file = gs.get_preview_file(item)
            if thumb_file:
                img.par.file = thumb_file
                img.bypass = False
            else:
                img.par.file = ""
                img.bypass = True
        else:
            card.par.display = False
            card.par.Shaderid = ""

def focus_inspector(slot_path):
    slot = op(slot_path)
    if not slot:
        return
    insp = STUDIO.op('ui_main/ui_sidepanel/inspector')
    if insp:
        insp.par.op = slot.path
    lbl_s = STUDIO.op('ui_main/ui_sidepanel/side_info/lbl_info')
    if lbl_s:
        if slot.name == 'audio_mod':
            lbl_s.par.text = "MODULATOR  ·  Audio & LFO Rack"
        else:
            sid = slot.par.Shaderid.eval() or "(empty)"
            title = slot.par.Shadertitle.eval() or ""
            lbl_s.par.text = f"{slot.name.upper()}  ·  {sid} — {title}"

def audition_shader(shader_id):
    if not shader_id:
        return
    STUDIO.par.Previewid = shader_id
    STUDIO.par.Monitormode = 'preview'
    STUDIO.par.Camyaw = 0.0
    STUDIO.par.Campitch = 0.0
    STUDIO.par.Camzoom = 1.0
    slot = ENGINE.op('slot_preview')
    ok, msg = gs.apply_shader_to_slot(slot, shader_id, activate=True)
    btn_pp = STUDIO.op('ui_topbar/btn_prev_pwr')
    if btn_pp:
        btn_pp.par.State = True
        btn_pp.par.text = "● PREVIEW"
    lbl = STUDIO.op('ui_main/ui_workspace/mon_bar/lbl_now')
    if lbl:
        lbl.par.text = f"{shader_id.upper()}   ·   {msg}"
    btn_fav = STUDIO.op('ui_main/ui_workspace/mon_bar/btn_fav')
    if btn_fav:
        is_f = gs.is_favorite(shader_id)
        btn_fav.par.State = is_f
        btn_fav.par.text = "★ FAV" if is_f else "☆ FAV"
    focus_inspector(slot.path)

def toggle_current_favorite():
    sid = STUDIO.par.Previewid.eval()
    if not sid:
        return
    is_f = gs.toggle_favorite(sid)
    btn_fav = STUDIO.op('ui_main/ui_workspace/mon_bar/btn_fav')
    if btn_fav:
        btn_fav.par.State = is_f
        btn_fav.par.text = "★ FAV" if is_f else "☆ FAV"
    refresh_browser()

def assign_to_slot(slot_idx, shader_id=None):
    if not shader_id:
        shader_id = STUDIO.par.Previewid.eval()
    if not shader_id:
        return
    slot = ENGINE.op(f'scene_{slot_idx}')
    if not slot:
        return
    if slot.par.Mix.eval() <= 0.001:
        slot.par.Mix = 1.0
    gs.apply_shader_to_slot(slot, shader_id, activate=True)
    sync_mixer_bypass(slot_idx)
    update_slot_ui(slot_idx)
    STUDIO.par.Monitormode = 'mix'
    focus_inspector(slot.path)

def toggle_slot_power(slot_idx, state=None):
    slot = ENGINE.op(f'scene_{slot_idx}')
    if not slot:
        return
    new_state = (not bool(slot.par.Active.eval())) if state is None else bool(state)
    gs.set_slot_active(slot, new_state)
    sync_mixer_bypass(slot_idx)
    update_slot_ui(slot_idx)

def cycle_slot_blend(slot_idx):
    slot = ENGINE.op(f'scene_{slot_idx}')
    if not slot:
        return
    cur = slot.par.Blendmode.eval()
    nxt = BLEND_ORDER[(BLEND_ORDER.index(cur) + 1) % len(BLEND_ORDER)] if cur in BLEND_ORDER else "over"
    slot.par.Blendmode = nxt
    update_slot_ui(slot_idx)

def set_slot_mix(slot_idx, val):
    global _IN_SYNC
    slot = ENGINE.op(f'scene_{slot_idx}')
    if not slot:
        return
    v = max(0.0, min(1.0, float(val)))
    prev_sync = _IN_SYNC
    _IN_SYNC = True
    try:
        if abs(float(slot.par.Mix.eval()) - v) > 1e-4:
            slot.par.Mix = v
        if STUDIO.par.Autooff.eval():
            should_active = v > 0.001
            if bool(slot.par.Active.eval()) != should_active:
                gs.set_slot_active(slot, should_active)
        sync_mixer_bypass(slot_idx)
        update_slot_ui(slot_idx)
    finally:
        _IN_SYNC = prev_sync

def sync_mixer_bypass(slot_idx):
    slot = ENGINE.op(f'scene_{slot_idx}')
    lvl = ENGINE.op(f'lvl_{slot_idx}')
    comp = ENGINE.op(f'comp_{slot_idx}')
    if not slot:
        return
    is_off = (not bool(slot.par.Active.eval())) or (float(slot.par.Mix.eval()) <= 0.001)
    if lvl:
        lvl.bypass = is_off
    if comp:
        comp.bypass = is_off

def update_slot_ui(slot_idx):
    slot = ENGINE.op(f'scene_{slot_idx}')
    row = STUDIO.op(f'ui_main/ui_workspace/mixer_panel/row_{slot_idx}')
    if not slot or not row:
        return
    sid = slot.par.Shaderid.eval()
    title = slot.par.Shadertitle.eval()
    act = bool(slot.par.Active.eval())
    mix_v = float(slot.par.Mix.eval())
    bm = slot.par.Blendmode.eval()

    row.op('lbl_slot_shader').par.text = f"{title}  ({sid})" if sid else "Empty slot — click LOAD"
    btn_pwr = row.op('btn_pwr')
    if btn_pwr:
        btn_pwr.par.State = act
        btn_pwr.par.text = f"● S{slot_idx}" if act else f"S{slot_idx}"
    btn_bl = row.op('btn_blend')
    if btn_bl:
        btn_bl.par.text = BLEND_SHORT.get(bm, "OVER")
    lbl_pct = row.op('fader_box/lbl_pct')
    if lbl_pct:
        lbl_pct.par.text = f"{int(round(mix_v * 100))}%" if act and mix_v > 0.001 else "OFF"

def set_global_resscale(scale):
    STUDIO.par.Globalresscale = float(scale)
    for name in ['slot_preview', 'scene_1', 'scene_2', 'scene_3', 'scene_4']:
        sl = ENGINE.op(name)
        if sl:
            sl.par.Resscale = float(scale)
            if sl.par.Active.eval():
                gs.set_slot_active(sl, True)

def toggle_preview_power():
    sl = ENGINE.op('slot_preview')
    if not sl:
        return
    new_s = not bool(sl.par.Active.eval())
    gs.set_slot_active(sl, new_s)
    btn_pp = STUDIO.op('ui_topbar/btn_prev_pwr')
    if btn_pp:
        btn_pp.par.State = new_s
        btn_pp.par.text = "● PREVIEW" if new_s else "○ PREVIEW"

def panic_all_off():
    gs.set_slot_active(ENGINE.op('slot_preview'), False)
    btn_pp = STUDIO.op('ui_topbar/btn_prev_pwr')
    if btn_pp:
        btn_pp.par.State = False
        btn_pp.par.text = "○ PREVIEW"
    for i in range(1, 5):
        sl = ENGINE.op(f'scene_{i}')
        gs.set_slot_active(sl, False)
        sync_mixer_bypass(i)
        update_slot_ui(i)

def spawn_standalone_comp(shader_id=None):
    if not shader_id:
        shader_id = STUDIO.par.Previewid.eval()
    if not shader_id:
        return
    scenes_root = op('/project1').op('scenes') or op('/project1').create(baseCOMP, 'scenes')
    safe_name = shader_id.replace('/', '_').replace('-', '_')
    if scenes_root.op(safe_name):
        scenes_root.op(safe_name).destroy()
    comp = scenes_root.create(baseCOMP, safe_name)
    frag = comp.create(textDAT, 'frag_dat')
    glsl = comp.create(glslmultiTOP, 'glsl')
    glsl.par.pixeldat = frag
    out1 = comp.create(outTOP, 'out1')
    out1.inputConnectors[0].connect(glsl)
    page = comp.appendCustomPage('GLSL Study')
    page.appendToggle('Active', label='Active')[0].val = True
    page.appendStr('Shaderid', label='Shader ID')[0].val = shader_id
    page.appendStr('Shadertitle', label='Title')[0]
    page.appendStr('Shadergroup', label='Group')[0]
    page.appendStr('Credits', label='Credits')[0]
    page.appendInt('Basewidth', label='Width')[0].val = 1280
    page.appendInt('Baseheight', label='Height')[0].val = 720
    page.appendFloat('Resscale', label='Scale')[0].val = 1.0
    page.appendFloat('Speed', label='Speed')[0].val = 1.0
    page.appendFloat('Timeval', label='Time')[0].expr = "(absTime.seconds * me.par.Speed) if me.par.Active else 0.0"
    comp.appendCustomPage('Uniforms')
    gs.apply_shader_to_slot(comp, shader_id, activate=True)
    ui.status = f"Spawned standalone shader COMP at {comp.path}"

def save_preset(slot_num=None):
    pnum = int(slot_num or STUDIO.par.Activepreset.eval())
    STUDIO.par.Activepreset = pnum
    data = gs.load_presets()
    slots_state = {}
    for i in range(1, 5):
        sl = ENGINE.op(f'scene_{i}')
        if not sl: continue
        upars = {}
        for cp in sl.customPages:
            if cp.name in ('Uniforms', 'Color & Post'):
                for p in cp.pars:
                    upars[p.name] = p.eval()
        slots_state[str(i)] = {
            'shader_id': sl.par.Shaderid.eval(),
            'active': bool(sl.par.Active.eval()),
            'mix': float(sl.par.Mix.eval()),
            'blend': sl.par.Blendmode.eval(),
            'speed': float(sl.par.Speed.eval()),
            'resscale': float(sl.par.Resscale.eval()),
            'pars': upars,
        }
    data[str(pnum)] = {
        'cam': [float(STUDIO.par.Camyaw.eval()), float(STUDIO.par.Campitch.eval()), float(STUDIO.par.Camzoom.eval())],
        'slots': slots_state,
    }
    gs.save_presets(data)
    ui.status = f"Saved Preset P{pnum} to presets.json"

def recall_preset(slot_num):
    pnum = int(slot_num)
    STUDIO.par.Activepreset = pnum
    data = gs.load_presets()
    p = data.get(str(pnum))
    if not p:
        ui.status = f"Preset P{pnum} is empty — click SAVE P# first"
        return
    cam = p.get('cam', [0.0, 0.0, 1.0])
    STUDIO.par.Camyaw, STUDIO.par.Campitch, STUDIO.par.Camzoom = cam[0], cam[1], cam[2]
    fade_targets = {}
    for i in range(1, 5):
        st = p.get('slots', {}).get(str(i))
        sl = ENGINE.op(f'scene_{i}')
        if not st or not sl: continue
        sid = st.get('shader_id', '')
        sl.par.Blendmode = st.get('blend', 'over')
        sl.par.Speed = float(st.get('speed', 1.0))
        sl.par.Resscale = float(st.get('resscale', 1.0))
        if sid:
            gs.apply_shader_to_slot(sl, sid, activate=bool(st.get('active', False)))
            for pname, pval in st.get('pars', {}).items():
                if hasattr(sl.par, pname):
                    try: setattr(sl.par, pname, pval)
                    except Exception: pass
        else:
            gs.set_slot_active(sl, False)
        fade_targets[i] = float(st.get('mix', 0.0)) if st.get('active', False) else 0.0
    STUDIO.par.Monitormode = 'mix'
    xf = ENGINE.op('xfade_exec')
    if xf:
        xf.module.start_fade(fade_targets, float(STUDIO.par.Crossfadesec.eval()))
    ui.status = f"Recalled Preset P{pnum} (crossfade {STUDIO.par.Crossfadesec.eval():.1f}s)"

def toggle_output_window():
    w = ENGINE.op('window_out')
    if not w: return
    if w.isOpen:
        w.par.winclose.pulse()
    else:
        w.par.winopen.pulse()

def toggle_spout(state=None):
    sp = ENGINE.op('spout_out')
    btn = STUDIO.op('ui_livebar/btn_spout')
    if not sp: return
    on = (sp.bypass) if state is None else bool(state)
    sp.bypass = not on
    if btn: btn.par.State = on

def toggle_ndi(state=None):
    nd = ENGINE.op('ndi_out')
    btn = STUDIO.op('ui_livebar/btn_ndi')
    if not nd: return
    on = (nd.bypass) if state is None else bool(state)
    nd.bypass = not on
    if btn: btn.par.State = on

def toggle_record(state=None):
    rec = ENGINE.op('rec_out')
    btn = STUDIO.op('ui_livebar/btn_rec')
    if not rec: return
    on = (not bool(rec.par.record.eval())) if state is None else bool(state)
    if on:
        gs.RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        rec.par.file = str(gs.RECORDINGS_DIR / f"glsl_studio_{ts}.mp4")
        rec.bypass = False
        rec.par.record = True
        ui.status = f"Recording -> {rec.par.file.eval()}"
    else:
        rec.par.record = False
        rec.bypass = True
        ui.status = "Recording stopped"
    if btn:
        btn.par.State = on
        btn.par.text = "■ STOP REC" if on else "● REC MP4"

def toggle_audio_mod(state=None):
    mc = ENGINE.op('audio_mod')
    btn = STUDIO.op('ui_livebar/btn_audio')
    if not mc: return
    on = (not bool(mc.par.Audioactive.eval())) if state is None else bool(state)
    mc.par.Audioactive = on
    mc.op('audio_in').par.active = on
    mc.op('audio_in').bypass = not on
    mc.op('analyze1').bypass = not on
    if btn: btn.par.State = on

def toggle_lfo_mod(state=None):
    mc = ENGINE.op('audio_mod')
    btn = STUDIO.op('ui_livebar/btn_lfo')
    if not mc: return
    on = (not bool(mc.par.Lfoactive.eval())) if state is None else bool(state)
    mc.par.Lfoactive = on
    mc.op('lfo1').bypass = not on
    if btn: btn.par.State = on

def toggle_osc(state=None):
    o = ENGINE.op('osc_in')
    btn = STUDIO.op('ui_livebar/btn_osc')
    if not o: return
    on = (not bool(o.par.active.eval())) if state is None else bool(state)
    o.par.active = on
    o.bypass = not on
    if btn: btn.par.State = on

def edit_active_glsl():
    insp = STUDIO.op('ui_main/ui_sidepanel/inspector')
    target = op(insp.par.op.eval()) if insp else ENGINE.op('slot_preview')
    if not target or not hasattr(target.par, 'Shaderid'): return
    sid = target.par.Shaderid.eval()
    meta = gs.get_shader_meta(sid)
    if not meta: return
    live_p = Path(meta['live'])
    full_p = live_p if live_p.is_absolute() else (gs.REPO_ROOT / meta['live'])
    if full_p.is_file():
        ui.viewFile(str(full_p))

def save_active_as_custom():
    insp = STUDIO.op('ui_main/ui_sidepanel/inspector')
    target = op(insp.par.op.eval()) if insp else ENGINE.op('slot_preview')
    if not target or not hasattr(target.par, 'Shaderid'): return
    sid = target.par.Shaderid.eval() or "shader"
    meta = gs.get_shader_meta(sid)
    if not meta: return
    live_p = Path(meta['live'])
    full_p = live_p if live_p.is_absolute() else (gs.REPO_ROOT / meta['live'])
    raw = full_p.read_text(encoding='utf-8', errors='ignore') if full_p.is_file() else target.op('frag_dat').text
    new_meta = gs.save_custom_shader(sid, raw)
    refresh_browser()
    ui.status = f"Saved custom shader: {new_meta['id']}"
'''

    # ------------------------------------------------------------------
    # TOP BAR (44px) — Brand, Telemetry Pill, Res Scale, Auto-FPS, Preview, Spawn, Panic
    # ------------------------------------------------------------------
    topbar = studio.create(containerCOMP, "ui_topbar")
    topbar.par.w = 1660
    topbar.par.h = 44
    topbar.par.hmode = "fill"
    topbar.par.align = "horizlr"
    topbar.par.alignorder = 0.0
    set_bg_border(topbar, "panel_header", "border_subtle")
    set_margins(topbar, l=10, r=10, t=8, b=8, spacing=6)

    # Electric cyan accent bar
    accent_bar = topbar.create(containerCOMP, "brand_accent")
    accent_bar.par.w = 3
    accent_bar.par.h = 26
    accent_bar.par.alignorder = 0.0
    accent_bar.par.bgcolorr, accent_bar.par.bgcolorg, accent_bar.par.bgcolorb, accent_bar.par.bgalpha = PALETTE["accent_cyan"]
    accent_bar.par.leftborder = accent_bar.par.rightborder = accent_bar.par.topborder = accent_bar.par.bottomborder = 0

    make_label(topbar, "lbl_brand", "GLSL STUDIES", w=116, h=28, font_size=14,
               color_key="text_bright", bold=True, order=0.1, pad_l=4)
    make_label(topbar, "lbl_sub", "STUDIO // 1,001", w=102, h=28, font_size=10,
               color_key="accent_cyan", bold=True, order=0.2)

    make_divider(topbar, "div_t1", h=22, order=0.5)

    # Telemetry Pill (dark recessed container)
    hud = topbar.create(containerCOMP, "hud_perf")
    hud.par.w = 278
    hud.par.h = 28
    hud.par.align = "horizlr"
    hud.par.alignorder = 1.0
    set_bg_border(hud, "canvas_deep", "border_subtle")
    set_margins(hud, l=8, r=8, t=2, b=2, spacing=8)

    lbl_fps = make_label(hud, "lbl_fps", "60.0 FPS · 0.0ms", w=126, h=24, font_size=10,
                         color_key="accent_cyan", bold=True, order=0.0)
    lbl_fps.par.text.expr = f"f\"{{op('{null_perf.path}')['fps'].eval():0.1f}} FPS  ·  {{op('{null_perf.path}')['msec'].eval():0.1f}}ms\""

    lbl_vram = make_label(hud, "lbl_vram", "VRAM 0%", w=130, h=24, font_size=10,
                          color_key="text_mid", bold=True, order=1.0, align_x="right")
    lbl_vram.par.text.expr = (
        f"f\"VRAM {{(op('{null_perf.path}')['gpu_mem_used'].eval() / max(1.0, op('{null_perf.path}')['total_gpu_mem'].eval()) * 100):0.0f}}% "
        f"({{op('{null_perf.path}')['gpu_mem_used'].eval()/1024:0.1f}}G)\""
    )
    vram_hi = f"(op('{null_perf.path}')['gpu_mem_used'].eval() / max(1.0, op('{null_perf.path}')['total_gpu_mem'].eval()) > 0.85)"
    lbl_vram.par.fontcolorr.expr = f"{PALETTE['red_border'][0]} if {vram_hi} else {PALETTE['text_mid'][0]}"
    lbl_vram.par.fontcolorg.expr = f"{PALETTE['red_border'][1]} if {vram_hi} else {PALETTE['text_mid'][1]}"
    lbl_vram.par.fontcolorb.expr = f"{PALETTE['red_border'][2]} if {vram_hi} else {PALETTE['text_mid'][2]}"

    # Flexible spacer
    sp_top = topbar.create(containerCOMP, "spacer_top")
    sp_top.par.w = 10
    sp_top.par.h = 28
    sp_top.par.hmode = "fill"
    sp_top.par.bgalpha = 0.0
    sp_top.par.alignorder = 1.5

    make_label(topbar, "lbl_res", "RES", w=28, h=28, font_size=10, color_key="text_dim", bold=True, order=2.0, align_x="right")
    for idx, (lbl_t, sc) in enumerate([("0.25x", 0.25), ("0.5x", 0.5), ("0.75x", 0.75), ("1.0x", 1.0)]):
        cond = f"abs(op('{studio.path}').par.Globalresscale.eval() - {sc}) < 0.05"
        b = make_pro_button(topbar, f"btn_res_{idx}", lbl_t, w=46, h=26, order=3.0 + idx * 0.1, active_expr=cond)
        pe = topbar.create(panelexecuteDAT, f"pe_res_{idx}")
        pe.par.panel = b.path
        pe.par.offtoon = True
        pe.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.set_global_resscale({sc})\n"

    make_divider(topbar, "div_t2", h=22, order=4.0)

    btn_afps = make_pro_button(topbar, "btn_autofps", "AUTO FPS", w=76, h=26, order=4.5, toggle=True, val=1, style="default")
    pe_af = topbar.create(panelexecuteDAT, "pe_autofps")
    pe_af.par.panel = btn_afps.path
    pe_af.par.offtoon = True
    pe_af.text = (
        f"def onOffToOn(panelValue):\n"
        f"    s = op('{studio.path}')\n"
        f"    nv = not bool(s.par.Autofps.eval())\n"
        f"    s.par.Autofps = nv\n"
        f"    op('{btn_afps.path}').par.State = nv\n"
    )

    btn_prev_pwr = make_pro_button(topbar, "btn_prev_pwr", "● PREVIEW", w=86, h=26, order=5.0, toggle=True, val=1, style="green")
    pe_pp = topbar.create(panelexecuteDAT, "pe_prev_pwr")
    pe_pp.par.panel = btn_prev_pwr.path
    pe_pp.par.offtoon = True
    pe_pp.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_preview_power()\n"

    btn_spawn = make_pro_button(topbar, "btn_spawn", "+ SPAWN COMP", w=102, h=26, order=6.0, style="primary")
    pe_sp = topbar.create(panelexecuteDAT, "pe_spawn")
    pe_sp.par.panel = btn_spawn.path
    pe_sp.par.offtoon = True
    pe_sp.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.spawn_standalone_comp()\n"

    btn_panic = make_pro_button(topbar, "btn_panic", "ALL OFF", w=74, h=26, order=7.0, style="red")
    pe_pa = topbar.create(panelexecuteDAT, "pe_panic")
    pe_pa.par.panel = btn_panic.path
    pe_pa.par.offtoon = True
    pe_pa.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.panic_all_off()\n"

    # ------------------------------------------------------------------
    # LIVE BAR (38px) — Presets P1..P6, Modulators, OSC, Pro Outputs
    # ------------------------------------------------------------------
    livebar = studio.create(containerCOMP, "ui_livebar")
    livebar.par.w = 1660
    livebar.par.h = 38
    livebar.par.hmode = "fill"
    livebar.par.align = "horizlr"
    livebar.par.alignorder = 0.5
    set_bg_border(livebar, "panel_bg", "border_subtle")
    set_margins(livebar, l=10, r=10, t=6, b=6, spacing=5)

    make_label(livebar, "lbl_pre", "PRESETS", w=54, h=26, font_size=10, color_key="text_dim", bold=True, order=0.0)
    for p_idx in range(1, 7):
        cond_pr = f"int(op('{studio.path}').par.Activepreset.eval()) == {p_idx}"
        bp = make_pro_button(livebar, f"btn_pre_{p_idx}", f"P{p_idx}", w=36, h=24, order=0.1 * p_idx, active_expr=cond_pr)
        pe_p = livebar.create(panelexecuteDAT, f"pe_pre_{p_idx}")
        pe_p.par.panel = bp.path
        pe_p.par.offtoon = True
        pe_p.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.recall_preset({p_idx})\n"

    btn_save_pre = make_pro_button(livebar, "btn_save_pre", "SAVE P#", w=68, h=24, order=1.0, style="primary")
    pe_sp_pre = livebar.create(panelexecuteDAT, "pe_save_pre")
    pe_sp_pre.par.panel = btn_save_pre.path
    pe_sp_pre.par.offtoon = True
    pe_sp_pre.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.save_preset()\n"

    make_divider(livebar, "div_l1", h=20, order=1.5)
    make_label(livebar, "lbl_mod", "MODULATION", w=74, h=26, font_size=10, color_key="text_dim", bold=True, order=2.0)

    btn_aud = make_pro_button(livebar, "btn_audio", "AUDIO IN", w=68, h=24, order=2.1, toggle=True, val=0, style="green")
    pe_aud = livebar.create(panelexecuteDAT, "pe_audio")
    pe_aud.par.panel = btn_aud.path
    pe_aud.par.offtoon = True
    pe_aud.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_audio_mod()\n"

    btn_lfo = make_pro_button(livebar, "btn_lfo", "LFO", w=46, h=24, order=2.2, toggle=True, val=0, style="green")
    pe_lfo = livebar.create(panelexecuteDAT, "pe_lfo")
    pe_lfo.par.panel = btn_lfo.path
    pe_lfo.par.offtoon = True
    pe_lfo.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_lfo_mod()\n"

    btn_mod_insp = make_pro_button(livebar, "btn_mod_pars", "MOD PARS", w=74, h=24, order=2.3)
    pe_mi = livebar.create(panelexecuteDAT, "pe_mod_pars")
    pe_mi.par.panel = btn_mod_insp.path
    pe_mi.par.offtoon = True
    pe_mi.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.focus_inspector('{mod_comp.path}')\n"

    btn_osc = make_pro_button(livebar, "btn_osc", "OSC :9000", w=76, h=24, order=2.4, toggle=True, val=0, style="default")
    pe_osc = livebar.create(panelexecuteDAT, "pe_osc")
    pe_osc.par.panel = btn_osc.path
    pe_osc.par.offtoon = True
    pe_osc.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_osc()\n"

    sp_live = livebar.create(containerCOMP, "spacer_live")
    sp_live.par.w = 10
    sp_live.par.h = 24
    sp_live.par.hmode = "fill"
    sp_live.par.bgalpha = 0.0
    sp_live.par.alignorder = 2.8

    make_divider(livebar, "div_l2", h=20, order=2.9)
    make_label(livebar, "lbl_out", "OUTPUT", w=50, h=26, font_size=10, color_key="text_dim", bold=True, order=3.0)

    btn_outwin = make_pro_button(livebar, "btn_outwin", "WINDOW", w=68, h=24, order=3.1)
    pe_ow = livebar.create(panelexecuteDAT, "pe_outwin")
    pe_ow.par.panel = btn_outwin.path
    pe_ow.par.offtoon = True
    pe_ow.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_output_window()\n"

    btn_spout = make_pro_button(livebar, "btn_spout", "SPOUT", w=58, h=24, order=3.2, toggle=True, val=0, style="green")
    pe_spt = livebar.create(panelexecuteDAT, "pe_spout")
    pe_spt.par.panel = btn_spout.path
    pe_spt.par.offtoon = True
    pe_spt.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_spout()\n"

    btn_ndi = make_pro_button(livebar, "btn_ndi", "NDI", w=46, h=24, order=3.3, toggle=True, val=0, style="green")
    pe_ndi = livebar.create(panelexecuteDAT, "pe_ndi")
    pe_ndi.par.panel = btn_ndi.path
    pe_ndi.par.offtoon = True
    pe_ndi.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_ndi()\n"

    btn_rec = make_pro_button(livebar, "btn_rec", "● REC MP4", w=84, h=24, order=3.4, toggle=True, val=0, style="rec")
    pe_rec = livebar.create(panelexecuteDAT, "pe_rec")
    pe_rec.par.panel = btn_rec.path
    pe_rec.par.offtoon = True
    pe_rec.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_record()\n"

    # ------------------------------------------------------------------
    # MAIN BODY (horizlr: Left Browser | Center Workspace | Right Side Panel)
    # ------------------------------------------------------------------
    ui_main = studio.create(containerCOMP, "ui_main")
    ui_main.par.w = 1660
    ui_main.par.h = 778
    ui_main.par.hmode = "fill"
    ui_main.par.vmode = "fill"
    ui_main.par.align = "horizlr"
    ui_main.par.alignorder = 1.0
    ui_main.par.bgalpha = 0.0
    set_margins(ui_main, l=6, r=6, t=6, b=6, spacing=6)

    # LEFT: BROWSER (536px)
    ui_browser = ui_main.create(containerCOMP, "ui_browser")
    ui_browser.par.w = 536
    ui_browser.par.h = 766
    ui_browser.par.vmode = "fill"
    ui_browser.par.align = "verttb"
    ui_browser.par.alignorder = 0.0
    set_bg_border(ui_browser, "panel_bg", "border_subtle")

    # Search & Filter Header (42px)
    b_head = ui_browser.create(containerCOMP, "browser_header")
    b_head.par.w = 536
    b_head.par.h = 42
    b_head.par.hmode = "fill"
    b_head.par.align = "horizlr"
    b_head.par.alignorder = 0.0
    set_bg_border(b_head, "panel_header", "border_subtle")
    set_margins(b_head, l=7, r=7, t=7, b=7, spacing=6)

    btn_grp = make_pro_button(b_head, "btn_grp", "GROUP: ALL ▼", w=168, h=28, order=0.0, style="default", font_size=10)
    pe_grp = b_head.create(panelexecuteDAT, "pe_grp")
    pe_grp.par.panel = btn_grp.path
    pe_grp.par.offtoon = True
    pe_grp.text = f"""def onOffToOn(panelValue):
    m = op('{ctrl_dat.path}').module
    groups = m.gs.get_groups()
    def onSel(info):
        g = info['item']
        op('{studio.path}').par.Group = g
        op('{studio.path}').par.Page = 0
        op('{btn_grp.path}').par.text = f"GROUP: {{g}} ▼"
        m.refresh_browser()
    op('/sys/TDTox/popMenu').Open(items=groups, callback=onSel)
"""

    fld_search = b_head.create(textCOMP, "fld_search")
    fld_search.par.w = 290
    fld_search.par.h = 28
    fld_search.par.hmode = "fill"
    fld_search.par.alignorder = 1.0
    fld_search.par.text = ""
    fld_search.par.editmode = "editable"
    fld_search.par.placeholdertext = "Search 1,001 shaders..."
    fld_search.par.font = "Bahnschrift"
    fld_search.par.fontsize = 11
    fld_search.par.alignx = "left"
    fld_search.par.aligny = "center"
    fld_search.par.textpaddingl = 8
    fld_search.par.bgcolorr, fld_search.par.bgcolorg, fld_search.par.bgcolorb, fld_search.par.bgalpha = PALETTE["canvas_deep"]
    fld_search.par.fontcolorr, fld_search.par.fontcolorg, fld_search.par.fontcolorb, fld_search.par.fontalpha = PALETTE["text_bright"]
    fld_search.par.borderar, fld_search.par.borderag, fld_search.par.borderab, fld_search.par.borderaalpha = PALETTE["border_hover"]
    fld_search.par.leftborder = fld_search.par.rightborder = fld_search.par.topborder = fld_search.par.bottomborder = 1

    fld_cb = b_head.op("fld_search_callbacks")
    if fld_cb:
        fld_cb.text = (
            f"def onValueChange(comp, value, prevValue):\n"
            f"    op('{studio.path}').par.Query = value\n"
            f"    op('{studio.path}').par.Page = 0\n"
            f"    op('{ctrl_dat.path}').module.refresh_browser()\n"
        )

    btn_clr = make_pro_button(b_head, "btn_clr", "✕", w=34, h=28, order=2.0, style="default", font_size=11)
    pe_clr = b_head.create(panelexecuteDAT, "pe_clr")
    pe_clr.par.panel = btn_clr.path
    pe_clr.par.offtoon = True
    pe_clr.text = (
        f"def onOffToOn(panelValue):\n"
        f"    op('{fld_search.path}').par.text = ''\n"
        f"    op('{studio.path}').par.Query = ''\n"
        f"    op('{studio.path}').par.Group = 'ALL'\n"
        f"    op('{studio.path}').par.Page = 0\n"
        f"    op('{btn_grp.path}').par.text = 'GROUP: ALL ▼'\n"
        f"    op('{ctrl_dat.path}').module.refresh_browser()\n"
    )

    # Browser 3x4 Grid (12 cards with clean 7px gutters)
    b_grid = ui_browser.create(containerCOMP, "browser_grid")
    b_grid.par.w = 536
    b_grid.par.h = 684
    b_grid.par.hmode = "fill"
    b_grid.par.vmode = "fill"
    b_grid.par.align = "gridrows"
    b_grid.par.alignmax = 3
    b_grid.par.alignorder = 1.0
    b_grid.par.bgalpha = 0.0
    set_margins(b_grid, l=8, r=8, t=8, b=8, spacing=7)

    for idx in range(12):
        card = b_grid.create(containerCOMP, f"card_{idx}")
        card.par.w = 168
        card.par.h = 161
        card.par.align = "verttb"
        card.par.alignorder = float(idx)
        set_bg_border(card, "panel_surface", "border_subtle")
        cpage = card.appendCustomPage("Card")
        cpage.appendStr("Shaderid", label="Shader ID")

        sel_expr = f"(me.par.Shaderid.eval() != '' and me.par.Shaderid.eval() == op('{studio.path}').par.Previewid.eval())"
        for c_i, ch in enumerate(("r", "g", "b")):
            getattr(card.par, f"bordera{ch}").expr = (
                f"{PALETTE['accent_cyan'][c_i]} if {sel_expr} "
                f"else ({PALETTE['border_hover'][c_i]} if me.panel.rollover else {PALETTE['border_subtle'][c_i]})"
            )
        card.par.borderaalpha.expr = f"1.0 if ({sel_expr} or me.panel.rollover) else 0.85"
        card.par.leftborder.expr = f"2 if {sel_expr} else 1"
        card.par.rightborder.expr = f"2 if {sel_expr} else 1"
        card.par.topborder.expr = f"2 if {sel_expr} else 1"
        card.par.bottomborder.expr = f"2 if {sel_expr} else 1"

        img = card.create(moviefileinTOP, "thumb_img")
        img.par.play = True
        img.nodeX = -100
        img.nodeY = 0

        thumb_view = card.create(containerCOMP, "thumb_view")
        thumb_view.par.w = 168
        thumb_view.par.h = 117
        thumb_view.par.hmode = "fill"
        thumb_view.par.top = img.path
        thumb_view.par.topfill = "best"
        thumb_view.par.alignorder = 0.0
        thumb_view.par.clickthrough = True
        thumb_view.par.bgcolorr, thumb_view.par.bgcolorg, thumb_view.par.bgcolorb, thumb_view.par.bgalpha = PALETTE["canvas_deep"]

        cap_box = card.create(containerCOMP, "cap_box")
        cap_box.par.w = 168
        cap_box.par.h = 44
        cap_box.par.hmode = "fill"
        cap_box.par.align = "verttb"
        cap_box.par.alignorder = 1.0
        cap_box.par.clickthrough = True
        cap_box.par.bgcolorr, cap_box.par.bgcolorg, cap_box.par.bgcolorb, cap_box.par.bgalpha = PALETTE["panel_header"]
        set_margins(cap_box, l=6, r=6, t=3, b=3, spacing=0)

        lt = make_label(cap_box, "lbl_title", f"Shader {idx}", w=156, h=20, font_size=10,
                        color_key="text_bright", bold=True, align_x="left", order=0.0, stretch_w=True)
        lt.par.clickthrough = True
        li = make_label(cap_box, "lbl_id", "", w=156, h=16, font_size=9,
                        color_key="text_dim", align_x="left", order=1.0, stretch_w=True)
        li.par.clickthrough = True

        pe_c = card.create(panelexecuteDAT, "pe_click")
        pe_c.par.panel = card.path
        pe_c.par.offtoon = True
        pe_c.text = (
            f"def onOffToOn(panelValue):\n"
            f"    sid = op('{card.path}').par.Shaderid.eval()\n"
            f"    op('{ctrl_dat.path}').module.audition_shader(sid)\n"
        )

    # Browser Footer (40px)
    b_foot = ui_browser.create(containerCOMP, "browser_footer")
    b_foot.par.w = 536
    b_foot.par.h = 40
    b_foot.par.hmode = "fill"
    b_foot.par.align = "horizlr"
    b_foot.par.alignorder = 2.0
    set_bg_border(b_foot, "panel_header", "border_subtle")
    set_margins(b_foot, l=8, r=8, t=6, b=6, spacing=8)

    btn_prev = make_pro_button(b_foot, "btn_prev", "◀ PREV", w=78, h=26, order=0.0)
    pe_pv = b_foot.create(panelexecuteDAT, "pe_prev")
    pe_pv.par.panel = btn_prev.path
    pe_pv.par.offtoon = True
    pe_pv.text = (
        f"def onOffToOn(panelValue):\n"
        f"    op('{studio.path}').par.Page = max(0, int(op('{studio.path}').par.Page.eval()) - 1)\n"
        f"    op('{ctrl_dat.path}').module.refresh_browser()\n"
    )

    make_label(b_foot, "lbl_count", "1,001 SHADERS", w=320, h=26, font_size=10,
               color_key="text_mid", bold=True, align_x="center", order=1.0, stretch_w=True)

    btn_next = make_pro_button(b_foot, "btn_next", "NEXT ▶", w=78, h=26, order=2.0)
    pe_nx = b_foot.create(panelexecuteDAT, "pe_next")
    pe_nx.par.panel = btn_next.path
    pe_nx.par.offtoon = True
    pe_nx.text = (
        f"def onOffToOn(panelValue):\n"
        f"    op('{studio.path}').par.Page = int(op('{studio.path}').par.Page.eval()) + 1\n"
        f"    op('{ctrl_dat.path}').module.refresh_browser()\n"
    )

    # ------------------------------------------------------------------
    # CENTER: WORKSPACE (Monitor + 4-Slot Pro Scene Mixer)
    # ------------------------------------------------------------------
    ui_ws = ui_main.create(containerCOMP, "ui_workspace")
    ui_ws.par.w = 740
    ui_ws.par.h = 766
    ui_ws.par.hmode = "fill"
    ui_ws.par.vmode = "fill"
    ui_ws.par.align = "verttb"
    ui_ws.par.alignorder = 1.0
    ui_ws.par.bgalpha = 0.0
    set_margins(ui_ws, l=0, r=0, t=0, b=0, spacing=6)

    # Monitor Card (Bar + Viewport)
    mon_card = ui_ws.create(containerCOMP, "mon_card")
    mon_card.par.w = 740
    mon_card.par.h = 548
    mon_card.par.hmode = "fill"
    mon_card.par.vmode = "fill"
    mon_card.par.align = "verttb"
    mon_card.par.alignorder = 0.0
    set_bg_border(mon_card, "panel_bg", "border_subtle")

    # Monitor Bar (38px) — kept directly under ui_workspace? Keep alias path ui_main/ui_workspace/mon_bar!
    mon_card.destroy()
    mon_bar = ui_ws.create(containerCOMP, "mon_bar")
    mon_bar.par.w = 740
    mon_bar.par.h = 38
    mon_bar.par.hmode = "fill"
    mon_bar.par.align = "horizlr"
    mon_bar.par.alignorder = 0.0
    set_bg_border(mon_bar, "panel_header", "border_subtle")
    set_margins(mon_bar, l=10, r=8, t=6, b=6, spacing=5)

    make_label(mon_bar, "lbl_now", "MECHANICAL/01  ·  Ready", w=300, h=26, font_size=11,
               color_key="text_bright", bold=True, order=0.0, stretch_w=True)

    btn_fav = make_pro_button(mon_bar, "btn_fav", "☆ FAV", w=64, h=24, order=0.5, toggle=True, val=0, style="gold")
    pe_fv = mon_bar.create(panelexecuteDAT, "pe_fav")
    pe_fv.par.panel = btn_fav.path
    pe_fv.par.offtoon = True
    pe_fv.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_current_favorite()\n"

    make_divider(mon_bar, "div_m1", h=20, order=0.8)

    btn_mode_prev = make_pro_button(mon_bar, "btn_mode_prev", "PREVIEW", w=78, h=24, order=1.0,
                                    active_expr=f"op('{studio.path}').par.Monitormode.eval() == 'preview'")
    pe_mp = mon_bar.create(panelexecuteDAT, "pe_mp")
    pe_mp.par.panel = btn_mode_prev.path
    pe_mp.par.offtoon = True
    pe_mp.text = f"def onOffToOn(panelValue):\n    op('{studio.path}').par.Monitormode = 'preview'\n"

    btn_mode_mix = make_pro_button(mon_bar, "btn_mode_mix", "SCENE MIX", w=86, h=24, order=2.0,
                                   active_expr=f"op('{studio.path}').par.Monitormode.eval() == 'mix'")
    pe_mm = mon_bar.create(panelexecuteDAT, "pe_mm")
    pe_mm.par.panel = btn_mode_mix.path
    pe_mm.par.offtoon = True
    pe_mm.text = f"def onOffToOn(panelValue):\n    op('{studio.path}').par.Monitormode = 'mix'\n"

    btn_rst_cam = make_pro_button(mon_bar, "btn_rst_cam", "RESET CAM", w=76, h=24, order=3.0)
    pe_rc = mon_bar.create(panelexecuteDAT, "pe_rst_cam")
    pe_rc.par.panel = btn_rst_cam.path
    pe_rc.par.offtoon = True
    pe_rc.text = (
        f"def onOffToOn(panelValue):\n"
        f"    s = op('{studio.path}')\n"
        f"    s.par.Camyaw = 0.0; s.par.Campitch = 0.0; s.par.Camzoom = 1.0\n"
        f"    s.par.Mouseu = 0.5; s.par.Mousev = 0.5\n"
    )

    # Interactive Monitor Viewport
    mon_view = ui_ws.create(containerCOMP, "mon_view")
    mon_view.par.w = 740
    mon_view.par.h = 508
    mon_view.par.hmode = "fill"
    mon_view.par.vmode = "fill"
    mon_view.par.top = engine.op("out_mon").path
    mon_view.par.topfill = "best"
    mon_view.par.alignorder = 1.0
    set_bg_border(mon_view, "canvas_deep", "border_subtle")

    pe_mouse = ui_ws.create(panelexecuteDAT, "pe_mon_mouse")
    pe_mouse.par.panel = mon_view.path
    pe_mouse.par.panelvalue = "select rselect"
    pe_mouse.par.offtoon = pe_mouse.par.ontooff = pe_mouse.par.whileon = True
    pe_mouse.text = f"""_last_u = None
_last_v = None

def onOffToOn(panelValue):
    global _last_u, _last_v
    mv = op('{mon_view.path}')
    s = op('{studio.path}')
    u = float(mv.panel.insideu)
    v = float(mv.panel.insidev)
    _last_u, _last_v = u, v
    s.par.Mouseu = u; s.par.Mousev = v
    s.par.Clicku = u; s.par.Clickv = v
    s.par.Mousedown = True

def whileOn(panelValue):
    global _last_u, _last_v
    mv = op('{mon_view.path}')
    s = op('{studio.path}')
    u = float(mv.panel.insideu)
    v = float(mv.panel.insidev)
    if _last_u is None:
        _last_u, _last_v = u, v
        return
    du = u - _last_u; dv = v - _last_v
    _last_u, _last_v = u, v
    if abs(du) < 1e-5 and abs(dv) < 1e-5:
        return
    s.par.Mouseu = u; s.par.Mousev = v
    if bool(mv.panel.rselect):
        s.par.Camzoom = max(0.2, min(4.0, float(s.par.Camzoom.eval()) - dv * 2.5))
    else:
        s.par.Camyaw = float(s.par.Camyaw.eval()) + du * 4.5
        s.par.Campitch = max(-1.4, min(1.4, float(s.par.Campitch.eval()) - dv * 3.0))

def onOnToOff(panelValue):
    global _last_u, _last_v
    _last_u = _last_v = None
    op('{studio.path}').par.Mousedown = False
"""

    pe_wheel = ui_ws.create(panelexecuteDAT, "pe_mon_wheel")
    pe_wheel.par.panel = mon_view.path
    pe_wheel.par.panelvalue = "wheel"
    pe_wheel.par.offtoon = pe_wheel.par.ontooff = pe_wheel.par.whileon = False
    pe_wheel.par.valuechange = True
    pe_wheel.text = f"""def onValueChange(panelValue):
    w = float(panelValue)
    if abs(w) < 1e-5:
        return
    s = op('{studio.path}')
    z = float(s.par.Camzoom.eval())
    s.par.Camzoom = max(0.2, min(4.0, z * (0.88 if w > 0 else 1.13)))
"""

    # 4-Slot Pro Scene Mixer Panel (208px)
    mixer = ui_ws.create(containerCOMP, "mixer_panel")
    mixer.par.w = 740
    mixer.par.h = 208
    mixer.par.hmode = "fill"
    mixer.par.align = "verttb"
    mixer.par.alignorder = 2.0
    set_bg_border(mixer, "panel_bg", "border_subtle")
    set_margins(mixer, l=6, r=6, t=6, b=6, spacing=5)

    make_label(mixer, "lbl_mix_hdr", "SCENE COMPOSITOR  ·  Drag faders to mix (Mix = 0% auto-bypasses GPU to 0ms)",
               w=728, h=20, font_size=10, color_key="text_dim", bold=True, order=0.0, stretch_w=True, pad_l=4)

    for i in range(1, 5):
        sl = scene_slots[i - 1]
        row = mixer.create(containerCOMP, f"row_{i}")
        row.par.w = 728
        row.par.h = 39
        row.par.hmode = "fill"
        row.par.align = "horizlr"
        row.par.alignorder = float(i)
        set_bg_border(row, "panel_surface", "border_subtle")
        set_margins(row, l=6, r=6, t=6, b=6, spacing=6)

        btn_pwr = make_pro_button(row, "btn_pwr", f"S{i}", w=52, h=26, order=0.0, toggle=True, val=0, style="green")
        pe_pw = row.create(panelexecuteDAT, "pe_pwr")
        pe_pw.par.panel = btn_pwr.path
        pe_pw.par.offtoon = True
        pe_pw.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_slot_power({i})\n"

        btn_assign = make_pro_button(row, "btn_assign", "LOAD", w=54, h=26, order=1.0, style="primary")
        pe_as = row.create(panelexecuteDAT, "pe_assign")
        pe_as.par.panel = btn_assign.path
        pe_as.par.offtoon = True
        pe_as.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.assign_to_slot({i})\n"

        make_label(row, "lbl_slot_shader", "Empty slot — click LOAD", w=210, h=26, font_size=11,
                   color_key="text_mid", bold=False, order=2.0, stretch_w=True, pad_l=4)

        # Custom GPU GLSL Glowing Cyan Fader (zero legacy TD gray slider!)
        fbox = row.create(containerCOMP, "fader_box")
        fbox.par.w = 186
        fbox.par.h = 26
        fbox.par.alignorder = 3.0
        fbox.par.leftborder = fbox.par.rightborder = fbox.par.topborder = fbox.par.bottomborder = 0

        fg = fbox.create(glslmultiTOP, "glsl_fader")
        fg.par.pixeldat = fader_dat.path
        fg.par.outputresolution = "custom"
        fg.par.resolutionw = 186
        fg.par.resolutionh = 26
        fg.par.vec.sequence.numBlocks = 3
        fg.par.vec0name = "uVal"
        fg.par.vec0valuex.expr = f"op('{sl.path}').par.Mix.eval()"
        fg.par.vec1name = "uHover"
        fg.par.vec1valuex.expr = f"float(op('{fbox.path}').panel.rollover)"
        fg.par.vec2name = "uActive"
        fg.par.vec2valuex.expr = f"float(op('{sl.path}').par.Active.eval())"

        fbox.par.top = fg.path
        fbox.par.topfill = "stretch"

        lp = make_label(fbox, "lbl_pct", "OFF", w=186, h=26, font_size=10, color_key="text_bright",
                        bold=True, align_x="right", order=0.0)
        lp.par.hmode = "fill"
        lp.par.vmode = "fill"
        lp.par.textpaddingr = 8
        lp.par.clickthrough = True

        pe_fd = row.create(panelexecuteDAT, "pe_fader")
        pe_fd.par.panel = fbox.path
        pe_fd.par.offtoon = pe_fd.par.ontooff = pe_fd.par.whileon = True
        pe_fd.text = f"""_last_u = None
def _apply():
    global _last_u
    u = max(0.0, min(1.0, float(op('{fbox.path}').panel.insideu)))
    if _last_u is not None and abs(u - _last_u) < 0.002:
        return
    _last_u = u
    op('{ctrl_dat.path}').module.set_slot_mix({i}, 0.0 if u < 0.02 else u)
def onOffToOn(panelValue):
    global _last_u
    _last_u = None
    _apply()
def whileOn(panelValue):
    _apply()
def onOnToOff(panelValue):
    _apply()
"""

        btn_bl = make_pro_button(row, "btn_blend", "OVER", w=54, h=26, order=4.0, style="default", font_size=9)
        pe_bl = row.create(panelexecuteDAT, "pe_blend")
        pe_bl.par.panel = btn_bl.path
        pe_bl.par.offtoon = True
        pe_bl.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.cycle_slot_blend({i})\n"

        btn_insp = make_pro_button(row, "btn_insp", "PARS", w=52, h=26, order=5.0, style="default", font_size=10)
        pe_in = row.create(panelexecuteDAT, "pe_insp")
        pe_in.par.panel = btn_insp.path
        pe_in.par.offtoon = True
        pe_in.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.focus_inspector('{sl.path}')\n"

    # ------------------------------------------------------------------
    # RIGHT SIDE PANEL: SCENE & SHADER PARAMETER INSPECTOR (372px)
    # ------------------------------------------------------------------
    side = ui_main.create(containerCOMP, "ui_sidepanel")
    side.par.w = 372
    side.par.h = 766
    side.par.vmode = "fill"
    side.par.align = "verttb"
    side.par.alignorder = 2.0
    set_bg_border(side, "panel_bg", "border_subtle")

    side_hdr = side.create(containerCOMP, "side_header")
    side_hdr.par.w = 372
    side_hdr.par.h = 42
    side_hdr.par.hmode = "fill"
    side_hdr.par.align = "horizlr"
    side_hdr.par.alignorder = 0.0
    set_bg_border(side_hdr, "panel_header", "border_subtle")
    set_margins(side_hdr, l=8, r=8, t=7, b=7, spacing=4)

    make_label(side_hdr, "lbl_side_title", "INSPECTOR", w=86, h=28, font_size=11,
               color_key="text_bright", bold=True, order=0.0)

    for idx_t, (tlabel, tpath) in enumerate([
        ("PREV", slot_preview.path),
        ("S1", f"{engine.path}/scene_1"),
        ("S2", f"{engine.path}/scene_2"),
        ("S3", f"{engine.path}/scene_3"),
        ("S4", f"{engine.path}/scene_4"),
    ]):
        cond_t = f"op('{side.path}/inspector') and op('{side.path}/inspector').par.op.eval() == '{tpath}'"
        bt = make_pro_button(side_hdr, f"btn_tgt_{idx_t}", tlabel, w=48, h=26, order=1.0 + idx_t * 0.1, active_expr=cond_t)
        pe_t = side_hdr.create(panelexecuteDAT, f"pe_tgt_{idx_t}")
        pe_t.par.panel = bt.path
        pe_t.par.offtoon = True
        pe_t.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.focus_inspector('{tpath}')\n"

    side_info = side.create(containerCOMP, "side_info")
    side_info.par.w = 372
    side_info.par.h = 30
    side_info.par.hmode = "fill"
    side_info.par.align = "horizlr"
    side_info.par.alignorder = 1.0
    set_bg_border(side_info, "canvas_deep", "border_subtle")
    set_margins(side_info, l=8, r=8, t=2, b=2, spacing=6)

    si_bar = side_info.create(containerCOMP, "si_accent")
    si_bar.par.w = 3
    si_bar.par.h = 16
    si_bar.par.alignorder = 0.0
    si_bar.par.bgcolorr, si_bar.par.bgcolorg, si_bar.par.bgcolorb, si_bar.par.bgalpha = PALETTE["accent_cyan"]
    si_bar.par.leftborder = si_bar.par.rightborder = si_bar.par.topborder = si_bar.par.bottomborder = 0

    make_label(side_info, "lbl_info", "SLOT_PREVIEW  ·  Ready", w=340, h=24, font_size=10,
               color_key="accent_cyan", bold=True, order=1.0, stretch_w=True)

    insp = side.create(parameterCOMP, "inspector")
    insp.par.w = 372
    insp.par.h = 652
    insp.par.hmode = "fill"
    insp.par.vmode = "fill"
    insp.par.alignorder = 2.0
    insp.par.op = slot_preview.path
    insp.par.custom = True
    insp.par.builtin = False
    insp.par.separators = False
    insp.par.header = True
    insp.par.bgcolorr, insp.par.bgcolorg, insp.par.bgcolorb, insp.par.bgalpha = PALETTE["panel_bg"]

    side_foot = side.create(containerCOMP, "side_footer")
    side_foot.par.w = 372
    side_foot.par.h = 42
    side_foot.par.hmode = "fill"
    side_foot.par.align = "horizlr"
    side_foot.par.alignorder = 3.0
    set_bg_border(side_foot, "panel_header", "border_subtle")
    set_margins(side_foot, l=8, r=8, t=7, b=7, spacing=6)

    btn_ed = make_pro_button(side_foot, "btn_edit_glsl", "EDIT GLSL", w=175, h=28, order=0.0, style="default")
    btn_ed.par.hmode = "fill"
    pe_ed = side_foot.create(panelexecuteDAT, "pe_edit_glsl")
    pe_ed.par.panel = btn_ed.path
    pe_ed.par.offtoon = True
    pe_ed.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.edit_active_glsl()\n"

    btn_sc = make_pro_button(side_foot, "btn_save_custom", "+ SAVE CUSTOM", w=175, h=28, order=1.0, style="primary")
    btn_sc.par.hmode = "fill"
    pe_sc = side_foot.create(panelexecuteDAT, "pe_save_custom")
    pe_sc.par.panel = btn_sc.path
    pe_sc.par.offtoon = True
    pe_sc.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.save_active_as_custom()\n"

    # Initialize browser and audition first shader
    ctrl_dat.module.refresh_browser()
    ctrl_dat.module.audition_shader("mechanical/01")

    print("GLSL Studies ProSlate Studio built successfully at", studio.path)


if __name__ == "__main__":
    build()
