"""
Builds /project1/glsl_studies_studio in TouchDesigner:
- ProSlate dark UI (/ui/colors, Bahnschrift Condensed, 1px borders, cyan accents)
- Paginated 1001-shader browser with .jpg previews, group filter & search
- Preview slot + 4 Scene Slots with Power ON/OFF, Mix/Blend, Speed, uOpen
- FPS & VRAM Optimization: Auto-bypass + 2x2 VRAM collapse for unused/muted/zero-mix slots
- Standalone COMP spawner (/project1/scenes) for using shaders in custom TD networks
"""
import sys
from pathlib import Path
from td import *
TD_ENGINE_DIR = str(Path(__file__).resolve().parent)
if TD_ENGINE_DIR not in sys.path:
    sys.path.insert(0, TD_ENGINE_DIR)

import td_glsl_studies as gs


PALETTE = {
    "panel_bg":       (0.025, 0.027, 0.032, 1.0),
    "panel_base":     (0.045, 0.048, 0.055, 0.98),
    "panel_header":   (0.055, 0.060, 0.070, 1.0),
    "panel_roll":     (0.075, 0.082, 0.095, 1.0),
    "panel_active":   (0.100, 0.110, 0.130, 1.0),
    "text_static":    (0.680, 0.700, 0.720, 1.0),
    "text_roll":      (1.000, 1.000, 1.000, 1.0),
    "text_active":    (0.920, 0.950, 0.980, 1.0),
    "text_dim":       (0.420, 0.440, 0.460, 1.0),
    "outline_static": (0.120, 0.130, 0.150, 0.6),
    "outline_active": (0.328, 0.472, 0.520, 1.0),
    "button_off":     (0.070, 0.075, 0.085, 0.85),
    "button_on":      (0.220, 0.380, 0.450, 1.0),
    "button_accent":  (0.328, 0.472, 0.520, 1.0),
    "warning_red":    (0.850, 0.180, 0.180, 1.0),
    "solo_gold":      (0.920, 0.720, 0.150, 1.0),
}


def set_bg_border(comp, bg_key="panel_base", border_key="outline_static"):
    bg = PALETTE[bg_key]
    bd = PALETTE[border_key]
    comp.par.bgcolorr, comp.par.bgcolorg, comp.par.bgcolorb, comp.par.bgalpha = bg
    comp.par.borderar, comp.par.borderag, comp.par.borderab, comp.par.borderaalpha = bd
    comp.par.leftborder = 1
    comp.par.rightborder = 1
    comp.par.topborder = 1
    comp.par.bottomborder = 1


def make_label(parent, name, text, w=120, h=24, font_size=11, color_key="text_static",
               bg_key=None, align_x="left", bold=False, order=0.0, stretch_w=False):
    lbl = parent.create(textCOMP, name)
    lbl.par.text = text
    lbl.par.font = "Bahnschrift"
    lbl.par.fontsize = font_size
    lbl.par.bold = bold
    lbl.par.alignx = align_x
    lbl.par.aligny = "center"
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


def make_button(parent, name, label, w=90, h=26, order=0.0, toggle=False, val=0,
                on_color="button_on", off_color="button_off", font_size=11):
    btn = parent.create(buttonCOMP, name)
    btn.par.buttontype = "toggledown" if toggle else "momentary"
    btn.par.label = label
    btn.par.w = w
    btn.par.h = h
    btn.par.alignorder = order
    btn.par.value0 = val
    c_on = PALETTE[on_color]
    c_off = PALETTE[off_color]
    btn.par.bgcolorr.expr = f"{c_on[0]} if me.panel.state else {c_off[0]}"
    btn.par.bgcolorg.expr = f"{c_on[1]} if me.panel.state else {c_off[1]}"
    btn.par.bgcolorb.expr = f"{c_on[2]} if me.panel.state else {c_off[2]}"
    btn.par.bgalpha = 1.0
    btn.par.borderar, btn.par.borderag, btn.par.borderab, btn.par.borderaalpha = PALETTE["outline_static"]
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
    p_rs.min = 0.25
    p_rs.max = 1.0
    p_rs.normMin = 0.25
    p_rs.normMax = 1.0

    p_spd = page.appendFloat("Speed", label="Speed")[0]
    p_spd.default = 1.0
    p_spd.val = 1.0
    p_spd.min = 0.0
    p_spd.max = 3.0
    p_spd.normMin = 0.0
    p_spd.normMax = 3.0

    p_tval = page.appendFloat("Timeval", label="Time Value")[0]
    p_tval.expr = "(absTime.seconds * me.par.Speed) if me.par.Active else 0.0"

    if not is_preview:
        p_mix = page.appendFloat("Mix", label="Scene Mix")[0]
        p_mix.default = 0.0
        p_mix.val = 0.0
        p_mix.min = 0.0
        p_mix.max = 1.0
        p_mix.normMin = 0.0
        p_mix.normMax = 1.0

        p_blend = page.appendMenu("Blendmode", label="Blend Mode")[0]
        p_blend.menuNames = ["over", "add", "screen", "multiply", "difference"]
        p_blend.menuLabels = ["Over", "Add", "Screen", "Multiply", "Difference"]
        p_blend.default = "over"
        p_blend.val = "over"

    # Interactive shader uniform controls
    upage = slot.appendCustomPage("Uniforms")
    for pname, plabel, dval, mn, mx in [
        ("Uopen", "Cutaway (uOpen)", 0.0, 0.0, 1.0),
        ("Uslide", "Slide (uSlide)", 0.0, 0.0, 1.0),
        ("Uexposure", "Exposure", 1.0, 0.1, 3.0),
        ("Useed", "Seed", 0.0, 0.0, 10.0),
        ("Uloop", "Loop", 0.0, 0.0, 1.0),
    ]:
        p = upage.appendFloat(pname, label=plabel)[0]
        p.default = dval
        p.val = dval
        p.min = mn
        p.max = mx
        p.normMin = mn
        p.normMax = mx

    for pname, plabel, mn, mx in [
        ("Ucammode", "Cam Mode", 0, 4),
        ("Ulightmode", "Light Mode", 0, 4),
        ("Uview", "View Mode", 0, 4),
        ("Udebug", "Debug Mode", 0, 4),
    ]:
        p = upage.appendInt(pname, label=plabel)[0]
        p.default = 0
        p.val = 0
        p.min = mn
        p.max = mx
        p.normMin = mn
        p.normMax = mx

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

    # Color & Post page (available on 100% of shaders, 0ms when at defaults)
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

    hsv = slot.create(hsvadjustTOP, "hsv")
    hsv.par.hueoffset.expr = "parent().par.Hueoffset.eval()"
    hsv.par.saturationmult.expr = "parent().par.Saturation.eval()"
    hsv.inputConnectors[0].connect(glsl)
    hsv.nodeX = 160
    hsv.nodeY = 0

    lvl_post = slot.create(levelTOP, "lvl_post")
    lvl_post.par.contrast.expr = "parent().par.Contrast.eval()"
    lvl_post.par.gamma1.expr = "parent().par.Gamma.eval()"
    lvl_post.par.brightness1.expr = "parent().par.Brightness.eval()"
    lvl_post.inputConnectors[0].connect(hsv)
    lvl_post.nodeX = 320
    lvl_post.nodeY = 0

    out1 = slot.create(outTOP, "out1")
    out1.inputConnectors[0].connect(lvl_post)
    out1.bypass = False if is_preview else True
    out1.nodeX = 480
    out1.nodeY = 0

    # Live parameter sync: editing Active / Resscale / Basewidth / Baseheight / Mix in Inspector updates GPU immediately
    pe_pars = slot.create(parameterexecuteDAT, "pe_slot_pars")
    pe_pars.par.op = slot.path
    pe_pars.par.pars = "Active Resscale Basewidth Baseheight Mix"
    pe_pars.par.valuechange = True
    pe_pars.nodeX = 0
    pe_pars.nodeY = -160
    pe_pars.text = (
        f"def onValueChange(par, prev):\n"
        f"    ctrl_op = op('/project1/glsl_studies_studio/engine/controller')\n"
        f"    if not ctrl_op: return\n"
        f"    m = ctrl_op.module\n"
        f"    sl = op('{slot.path}')\n"
        f"    if par.name == 'Active':\n"
        f"        m.gs.set_slot_active(sl, bool(par.eval()))\n"
        f"    elif par.name in ('Resscale', 'Basewidth', 'Baseheight'):\n"
        f"        if sl.par.Active.eval():\n"
        f"            m.gs.set_slot_active(sl, True)\n"
        f"    elif par.name == 'Mix' and {not is_preview}:\n"
        f"        m.set_slot_mix({slot_index}, float(par.eval()))\n"
        f"    if {not is_preview}:\n"
        f"        m.sync_mixer_bypass({slot_index})\n"
        f"        m.update_slot_ui({slot_index})\n"
    )

    return slot


def build():
    p1 = op("/project1")
    existing = p1.op("glsl_studies_studio")
    if existing:
        existing.destroy()

    # Main Studio Container
    studio = p1.create(containerCOMP, "glsl_studies_studio")
    studio.nodeX = 400
    studio.nodeY = 200
    studio.par.w = 1640
    studio.par.h = 840
    studio.par.align = "verttb"
    set_bg_border(studio, "panel_bg", "outline_static")

    # Studio Custom Parameters
    spage = studio.appendCustomPage("Studio")
    p_page = spage.appendInt("Page", label="Browser Page")[0]
    p_page.default = 0
    p_page.val = 0
    p_grp = spage.appendStr("Group", label="Active Group")[0]
    p_grp.default = "ALL"
    p_grp.val = "ALL"
    p_qry = spage.appendStr("Query", label="Search Query")[0]
    p_qry.default = ""
    p_qry.val = ""
    p_sel_slot = spage.appendInt("Selectedslot", label="Selected Scene Slot (1-4)")[0]
    p_sel_slot.default = 1
    p_sel_slot.val = 1
    p_auto_off = spage.appendToggle("Autooff", label="Auto-Off Unused Shaders (Mix==0)")[0]
    p_auto_off.default = True
    p_auto_off.val = True
    p_auto_fps = spage.appendToggle("Autofps", label="Adaptive Auto-FPS Scaling (<42 FPS)")[0]
    p_auto_fps.default = True
    p_auto_fps.val = True
    p_grs = spage.appendFloat("Globalresscale", label="Global Res Scale")[0]
    p_grs.default = 0.5
    p_grs.val = 0.5
    p_mon_mode = spage.appendMenu("Monitormode", label="Monitor Source")[0]
    p_mon_mode.menuNames = ["preview", "mix"]
    p_mon_mode.menuLabels = ["Preview Audition", "Scene Mix Output"]
    p_mon_mode.default = "preview"
    p_mon_mode.val = "preview"
    p_prev_sid = spage.appendStr("Previewid", label="Preview Shader ID")[0]
    p_prev_sid.val = "mechanical/01"
    p_act_pre = spage.appendInt("Activepreset", label="Active Preset (1-6)")[0]
    p_act_pre.default = 1
    p_act_pre.val = 1
    p_xfade = spage.appendFloat("Crossfadesec", label="Preset Crossfade (s)")[0]
    p_xfade.default = 1.0
    p_xfade.val = 1.0

    # Interactive Camera / Mouse state (driven by mon_view mouse drag)
    spage.appendFloat("Mouseu", label="Mouse U")[0].val = 0.5
    spage.appendFloat("Mousev", label="Mouse V")[0].val = 0.5
    spage.appendFloat("Clicku", label="Click U")[0].val = 0.5
    spage.appendFloat("Clickv", label="Click V")[0].val = 0.5
    spage.appendToggle("Mousedown", label="Mouse Down")[0].val = False
    spage.appendFloat("Camyaw", label="Camera Yaw (rad)")[0].val = 0.0
    spage.appendFloat("Campitch", label="Camera Pitch (rad)")[0].val = 0.0
    p_cz = spage.appendFloat("Camzoom", label="Camera Zoom")[0]
    p_cz.default = 1.0
    p_cz.val = 1.0

    # ------------------------------------------------------------------
    # ENGINE SUBSYSTEM (/project1/glsl_studies_studio/engine)
    # ------------------------------------------------------------------
    engine = studio.create(baseCOMP, "engine")
    engine.nodeX = -300
    engine.nodeY = -300

    slot_preview = build_shader_slot(engine, "slot_preview", 0, is_preview=True)
    scene_slots = [build_shader_slot(engine, f"scene_{i}", i, is_preview=False) for i in range(1, 5)]

    # Scene Mixer inside engine: chains scene_1..4 with Level TOPs (opacity) and Composite TOPs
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

    # Monitor Switch inside engine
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

    # Studio Output TOP (connects Scene Mix to /project1/glsl_studies_studio/out1)
    studio_out = studio.create(outTOP, "out1")
    studio_out.inputConnectors[0].connect(engine.op("out_mix"))
    studio_out.nodeX = 200
    studio_out.nodeY = -300

    # ------------------------------------------------------------------
    # PRO LIVE OUTPUTS: Fullscreen Window, Spout, NDI, MP4 Recorder
    # ------------------------------------------------------------------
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

    # ------------------------------------------------------------------
    # AUDIO-REACTIVITY + LFO MODULATOR RACK (0ms when bypassed)
    # ------------------------------------------------------------------
    mod_comp = engine.create(baseCOMP, "audio_mod")
    mod_comp.nodeX = 500
    mod_comp.nodeY = -650
    mpage = mod_comp.appendCustomPage("Modulator")
    mpage.appendToggle("Audioactive", label="Audio In Active")[0].val = False
    mpage.appendToggle("Lfoactive", label="LFO Active")[0].val = False
    p_lfreq = mpage.appendFloat("Lfofreq", label="LFO Frequency (Hz)")[0]
    p_lfreq.default = 0.25
    p_lfreq.val = 0.25
    p_mamt = mpage.appendFloat("Modamount", label="Modulation Amount")[0]
    p_mamt.default = 0.5
    p_mamt.val = 0.5
    p_mtgt = mpage.appendMenu("Modtarget", label="Mod Target")[0]
    p_mtgt.menuNames = ["camyaw", "hue", "speed", "uopen"]
    p_mtgt.menuLabels = ["Camera Orbit (Yaw)", "Hue Shift", "Shader Speed", "Cutaway (uOpen)"]
    p_mtgt.val = "camyaw"

    ain = mod_comp.create(audiodeviceinCHOP, "audio_in")
    ain.par.active = False
    ain.bypass = True
    ain.nodeX = -200
    ain.nodeY = 80
    anlz = mod_comp.create(analyzeCHOP, "analyze1")
    anlz.par.function = "rms"
    anlz.bypass = True
    anlz.inputConnectors[0].connect(ain)
    anlz.nodeX = 0
    anlz.nodeY = 80
    null_aud = mod_comp.create(nullCHOP, "null_audio")
    null_aud.inputConnectors[0].connect(anlz)
    null_aud.nodeX = 200
    null_aud.nodeY = 80

    lfo = mod_comp.create(lfoCHOP, "lfo1")
    lfo.par.frequency.expr = "parent().par.Lfofreq.eval()"
    lfo.bypass = True
    lfo.nodeX = -200
    lfo.nodeY = -80
    null_lfo = mod_comp.create(nullCHOP, "null_lfo")
    null_lfo.inputConnectors[0].connect(lfo)
    null_lfo.nodeX = 0
    null_lfo.nodeY = -80

    mod_exec = mod_comp.create(executeDAT, "mod_exec")
    mod_exec.par.framestart = True
    mod_exec.nodeX = 200
    mod_exec.nodeY = -80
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

    # ------------------------------------------------------------------
    # OSC BRIDGE (Port 9000, inactive by default -> 0ms overhead)
    # ------------------------------------------------------------------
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

    # Preset Crossfade Engine (runs only during an active fade)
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

    # Telemetry Perform CHOP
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

    # Adaptive Auto-FPS Guard (checks every 30 frames -> ~0.00ms overhead)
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

    # Update page counter label
    lbl_cnt = STUDIO.op('ui_main/ui_browser/browser_footer/lbl_count')
    if lbl_cnt:
        lbl_cnt.par.text = f"{total} shaders | Page {page + 1}/{max_page + 1}"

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
            card.op('lbl_title').par.text = prefix + item['title']
            card.op('lbl_id').par.text = item['id']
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
    lbl_s = STUDIO.op('ui_main/ui_sidepanel/side_info')
    if lbl_s:
        sid = slot.par.Shaderid.eval() or "(empty)"
        title = slot.par.Shadertitle.eval() or ""
        lbl_s.par.text = f"  {slot.name.upper()}  |  {sid} — {title}"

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
    btn_pp = STUDIO.op('ui_topbar/btn_prev_pwr') or STUDIO.op('ui_topbar/btn_prev_pwr1')
    if btn_pp:
        btn_pp.par.value0 = 1
    lbl = STUDIO.op('ui_main/ui_workspace/mon_bar/lbl_now')
    if lbl:
        lbl.par.text = f"PREVIEW: {shader_id} — {msg}"
    btn_fav = STUDIO.op('ui_main/ui_workspace/mon_bar/btn_fav') or STUDIO.op('ui_main/ui_workspace/mon_bar/btn_fav1')
    if btn_fav:
        is_f = gs.is_favorite(shader_id)
        btn_fav.par.value0 = 1 if is_f else 0
        btn_fav.par.label = "★ FAV" if is_f else "☆ FAV"
    focus_inspector(slot.path)

def toggle_current_favorite():
    sid = STUDIO.par.Previewid.eval()
    if not sid:
        return
    is_f = gs.toggle_favorite(sid)
    btn_fav = STUDIO.op('ui_main/ui_workspace/mon_bar/btn_fav') or STUDIO.op('ui_main/ui_workspace/mon_bar/btn_fav1')
    if btn_fav:
        btn_fav.par.value0 = 1 if is_f else 0
        btn_fav.par.label = "★ FAV" if is_f else "☆ FAV"
    refresh_browser()

def assign_to_slot(slot_idx, shader_id=None):
    if not shader_id:
        shader_id = STUDIO.par.Previewid.eval()
    if not shader_id:
        return
    slot = ENGINE.op(f'scene_{slot_idx}')
    if not slot:
        return
    # Activate if Mix > 0 or force active at 1.0 mix if currently 0
    if slot.par.Mix.eval() <= 0.001:
        slot.par.Mix = 1.0
    gs.apply_shader_to_slot(slot, shader_id, activate=True)
    sync_mixer_bypass(slot_idx)
    update_slot_ui(slot_idx)
    STUDIO.par.Monitormode = 'mix'
    focus_inspector(slot.path)

def toggle_slot_power(slot_idx, state):
    slot = ENGINE.op(f'scene_{slot_idx}')
    if slot:
        gs.set_slot_active(slot, bool(state))
        sync_mixer_bypass(slot_idx)
        update_slot_ui(slot_idx)

def set_slot_mix(slot_idx, val):
    slot = ENGINE.op(f'scene_{slot_idx}')
    if not slot:
        return
    slot.par.Mix = float(val)
    if STUDIO.par.Autooff.eval():
        should_active = float(val) > 0.001
        if bool(slot.par.Active.eval()) != should_active:
            gs.set_slot_active(slot, should_active)
            update_slot_ui(slot_idx)
    sync_mixer_bypass(slot_idx)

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
    sid = slot.par.Shaderid.eval() or "(empty)"
    act = bool(slot.par.Active.eval())
    row.op('lbl_slot_shader').par.text = f"S{slot_idx}: {sid}"
    sld = row.op('sld_mix') or row.op('sld_mix1')
    if sld and abs(float(sld.par.value0.eval()) - float(slot.par.Mix.eval())) > 0.01:
        sld.par.value0 = float(slot.par.Mix.eval())
    btn_pwr = row.op('btn_pwr') or row.op('btn_pwr1')
    if btn_pwr and int(btn_pwr.par.value0.eval()) != (1 if act else 0):
        btn_pwr.par.value0 = 1 if act else 0

def set_global_resscale(scale):
    STUDIO.par.Globalresscale = float(scale)
    for name in ['slot_preview', 'scene_1', 'scene_2', 'scene_3', 'scene_4']:
        sl = ENGINE.op(name)
        if sl:
            sl.par.Resscale = float(scale)
            if sl.par.Active.eval():
                gs.set_slot_active(sl, True)

def panic_all_off():
    gs.set_slot_active(ENGINE.op('slot_preview'), False)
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
    # Build minimal slot structure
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
    upage = comp.appendCustomPage('Uniforms')
    for pname, dval in [('Uopen', 0.0), ('Uslide', 0.0), ('Uexposure', 1.0), ('Useed', 0.0), ('Uloop', 0.0)]:
        upage.appendFloat(pname, label=pname)[0].val = dval
    for pname in ['Ucammode', 'Ulightmode', 'Uview', 'Udebug']:
        upage.appendInt(pname, label=pname)[0].val = 0
    gs.apply_shader_to_slot(comp, shader_id, activate=True)
    ui.status = f"Spawned standalone shader COMP at {comp.path}"

# --- PRO LIVE FEATURES: Presets, Output, Spout/NDI, REC, Audio/LFO, OSC, Edit/Save GLSL ---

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

def toggle_spout(state):
    sp = ENGINE.op('spout_out')
    if sp: sp.bypass = not bool(state)

def toggle_ndi(state):
    nd = ENGINE.op('ndi_out')
    if nd: nd.bypass = not bool(state)

def toggle_record(state):
    rec = ENGINE.op('rec_out')
    if not rec: return
    if bool(state):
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

def toggle_audio_mod(state):
    mc = ENGINE.op('audio_mod')
    if not mc: return
    on = bool(state)
    mc.par.Audioactive = on
    mc.op('audio_in').par.active = on
    mc.op('audio_in').bypass = not on
    mc.op('analyze1').bypass = not on

def toggle_lfo_mod(state):
    mc = ENGINE.op('audio_mod')
    if not mc: return
    on = bool(state)
    mc.par.Lfoactive = on
    mc.op('lfo1').bypass = not on

def toggle_osc(state):
    o = ENGINE.op('osc_in')
    if not o: return
    on = bool(state)
    o.par.active = on
    o.bypass = not on

def edit_active_glsl():
    insp = STUDIO.op('ui_main/ui_sidepanel/inspector')
    target = op(insp.par.op.eval()) if insp else ENGINE.op('slot_preview')
    if not target: return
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
    if not target: return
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
    # TOP BAR (40px) — Title, FPS/VRAM Telemetry, Res Scale, Panic Off
    # ------------------------------------------------------------------
    topbar = studio.create(containerCOMP, "ui_topbar")
    topbar.par.w = 1320
    topbar.par.h = 40
    topbar.par.hmode = "fill"
    topbar.par.align = "horizlr"
    topbar.par.alignorder = 0.0
    set_bg_border(topbar, "panel_header", "outline_static")

    make_label(topbar, "lbl_brand", "  GLSL STUDIES // 1,001 SHADERS ENGINE", w=300, h=40,
               font_size=14, color_key="text_active", bold=True, order=0.0)

    # FPS & VRAM HUD
    hud = topbar.create(containerCOMP, "hud_perf")
    hud.par.w = 290
    hud.par.h = 40
    hud.par.align = "horizlr"
    hud.par.alignorder = 1.0
    hud.par.bgalpha = 0.0

    lbl_fps = make_label(hud, "lbl_fps", "60.0 FPS | 0.0ms", w=140, h=40, font_size=11,
                         color_key="outline_active", bold=True, order=0.0)
    lbl_fps.par.text.expr = f"f\"{{op('{null_perf.path}')['fps'].eval():0.1f}} FPS  {{op('{null_perf.path}')['msec'].eval():0.1f}}ms\""

    lbl_vram = make_label(hud, "lbl_vram", "VRAM 0%", w=150, h=40, font_size=11,
                          color_key="text_static", order=1.0)
    lbl_vram.par.text.expr = (
        f"f\"VRAM {{(op('{null_perf.path}')['gpu_mem_used'].eval() / max(1.0, op('{null_perf.path}')['total_gpu_mem'].eval()) * 100):0.0f}}% "
        f"({{op('{null_perf.path}')['gpu_mem_used'].eval()/1024:0.1f}}G)\""
    )

    # Resolution Scale buttons (with active highlight)
    make_label(topbar, "lbl_res", "RES SCALE:", w=70, h=40, font_size=10, color_key="text_dim", order=2.0)
    c_on = PALETTE["button_on"]
    c_off = PALETTE["button_off"]
    for idx, (lbl_t, sc) in enumerate([("0.25x", 0.25), ("0.5x", 0.5), ("0.75x", 0.75), ("1.0x", 1.0)]):
        b = make_button(topbar, f"btn_res_{idx}", lbl_t, w=48, h=28, order=3.0 + idx * 0.1)
        cond = f"abs(op('{studio.path}').par.Globalresscale.eval() - {sc}) < 0.05"
        b.par.bgcolorr.expr = f"{c_on[0]} if {cond} else {c_off[0]}"
        b.par.bgcolorg.expr = f"{c_on[1]} if {cond} else {c_off[1]}"
        b.par.bgcolorb.expr = f"{c_on[2]} if {cond} else {c_off[2]}"
        pe = topbar.create(panelexecuteDAT, f"pe_res_{idx}")
        pe.par.panel = b.path
        pe.par.offtoon = True
        pe.par.ontooff = False
        pe.par.whileon = False
        pe.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.set_global_resscale({sc})\n"

    # Auto-FPS Toggle
    btn_afps = make_button(topbar, "btn_autofps", "AUTO FPS", w=78, h=28, order=4.5, toggle=True, val=1)
    pe_af = topbar.create(panelexecuteDAT, "pe_autofps")
    pe_af.par.panel = btn_afps.path
    pe_af.par.offtoon = True
    pe_af.par.ontooff = True
    pe_af.text = (
        f"def onOffToOn(panelValue):\n    op('{studio.path}').par.Autofps = True\n"
        f"def onOnToOff(panelValue):\n    op('{studio.path}').par.Autofps = False\n"
    )

    # Preview Power Toggle
    btn_prev_pwr = make_button(topbar, "btn_prev_pwr", "PREVIEW ON", w=95, h=28, order=5.0, toggle=True, val=1)
    pe_pp = topbar.create(panelexecuteDAT, "pe_prev_pwr")
    pe_pp.par.panel = btn_prev_pwr.path
    pe_pp.par.offtoon = True
    pe_pp.par.ontooff = True
    pe_pp.par.whileon = False
    pe_pp.text = (
        f"def onOffToOn(panelValue):\n"
        f"    import sys\n"
        f"    op('{ctrl_dat.path}').module.gs.set_slot_active(op('{slot_preview.path}'), True)\n"
        f"def onOnToOff(panelValue):\n"
        f"    op('{ctrl_dat.path}').module.gs.set_slot_active(op('{slot_preview.path}'), False)\n"
    )

    # Spawn Standalone COMP
    btn_spawn = make_button(topbar, "btn_spawn", "+ SPAWN COMP", w=110, h=28, order=6.0, off_color="button_accent")
    pe_sp = topbar.create(panelexecuteDAT, "pe_spawn")
    pe_sp.par.panel = btn_spawn.path
    pe_sp.par.offtoon = True
    pe_sp.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.spawn_standalone_comp()\n"

    # Panic All Off
    btn_panic = make_button(topbar, "btn_panic", "ALL OFF (FPS)", w=95, h=28, order=7.0, off_color="warning_red")
    pe_pa = topbar.create(panelexecuteDAT, "pe_panic")
    pe_pa.par.panel = btn_panic.path
    pe_pa.par.offtoon = True
    pe_pa.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.panic_all_off()\n"

    # ------------------------------------------------------------------
    # LIVE BAR (34px) — Presets P1..P6, Audio/LFO, OSC, Output, Spout/NDI, REC
    # ------------------------------------------------------------------
    livebar = studio.create(containerCOMP, "ui_livebar")
    livebar.par.w = 1640
    livebar.par.h = 34
    livebar.par.hmode = "fill"
    livebar.par.align = "horizlr"
    livebar.par.alignorder = 0.5
    set_bg_border(livebar, "panel_base", "outline_static")

    make_label(livebar, "lbl_pre", "  PRESETS:", w=74, h=34, font_size=10, color_key="text_dim", order=0.0)
    for p_idx in range(1, 7):
        bp = make_button(livebar, f"btn_pre_{p_idx}", f"P{p_idx}", w=40, h=24, order=0.1 * p_idx)
        cond_pr = f"int(op('{studio.path}').par.Activepreset.eval()) == {p_idx}"
        bp.par.bgcolorr.expr = f"{c_on[0]} if {cond_pr} else {c_off[0]}"
        bp.par.bgcolorg.expr = f"{c_on[1]} if {cond_pr} else {c_off[1]}"
        bp.par.bgcolorb.expr = f"{c_on[2]} if {cond_pr} else {c_off[2]}"
        pe_p = livebar.create(panelexecuteDAT, f"pe_pre_{p_idx}")
        pe_p.par.panel = bp.path
        pe_p.par.offtoon = True
        pe_p.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.recall_preset({p_idx})\n"

    btn_save_pre = make_button(livebar, "btn_save_pre", "SAVE P#", w=70, h=24, order=1.0, off_color="button_accent")
    pe_sp_pre = livebar.create(panelexecuteDAT, "pe_save_pre")
    pe_sp_pre.par.panel = btn_save_pre.path
    pe_sp_pre.par.offtoon = True
    pe_sp_pre.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.save_preset()\n"

    make_label(livebar, "lbl_mod", "   MOD & IO:", w=85, h=34, font_size=10, color_key="text_dim", order=2.0)

    btn_aud = make_button(livebar, "btn_audio", "AUDIO", w=65, h=24, order=2.1, toggle=True, val=0)
    pe_aud = livebar.create(panelexecuteDAT, "pe_audio")
    pe_aud.par.panel = btn_aud.path
    pe_aud.par.offtoon = pe_aud.par.ontooff = True
    pe_aud.text = (
        f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_audio_mod(True)\n"
        f"def onOnToOff(panelValue):\n    op('{ctrl_dat.path}').module.toggle_audio_mod(False)\n"
    )

    btn_lfo = make_button(livebar, "btn_lfo", "LFO", w=52, h=24, order=2.2, toggle=True, val=0)
    pe_lfo = livebar.create(panelexecuteDAT, "pe_lfo")
    pe_lfo.par.panel = btn_lfo.path
    pe_lfo.par.offtoon = pe_lfo.par.ontooff = True
    pe_lfo.text = (
        f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_lfo_mod(True)\n"
        f"def onOnToOff(panelValue):\n    op('{ctrl_dat.path}').module.toggle_lfo_mod(False)\n"
    )

    btn_mod_insp = make_button(livebar, "btn_mod_pars", "MOD PARS", w=78, h=24, order=2.3)
    pe_mi = livebar.create(panelexecuteDAT, "pe_mod_pars")
    pe_mi.par.panel = btn_mod_insp.path
    pe_mi.par.offtoon = True
    pe_mi.text = f"def onOffToOn(panelValue):\n    op('{studio.path}/ui_main/ui_sidepanel/inspector').par.op = '{mod_comp.path}'\n"

    btn_osc = make_button(livebar, "btn_osc", "OSC :9000", w=80, h=24, order=2.4, toggle=True, val=0)
    pe_osc = livebar.create(panelexecuteDAT, "pe_osc")
    pe_osc.par.panel = btn_osc.path
    pe_osc.par.offtoon = pe_osc.par.ontooff = True
    pe_osc.text = (
        f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_osc(True)\n"
        f"def onOnToOff(panelValue):\n    op('{ctrl_dat.path}').module.toggle_osc(False)\n"
    )

    make_label(livebar, "lbl_out", "   OUTPUT:", w=75, h=34, font_size=10, color_key="text_dim", order=3.0)

    btn_outwin = make_button(livebar, "btn_outwin", "OUT WIN", w=76, h=24, order=3.1)
    pe_ow = livebar.create(panelexecuteDAT, "pe_outwin")
    pe_ow.par.panel = btn_outwin.path
    pe_ow.par.offtoon = True
    pe_ow.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_output_window()\n"

    btn_spout = make_button(livebar, "btn_spout", "SPOUT", w=64, h=24, order=3.2, toggle=True, val=0)
    pe_spt = livebar.create(panelexecuteDAT, "pe_spout")
    pe_spt.par.panel = btn_spout.path
    pe_spt.par.offtoon = pe_spt.par.ontooff = True
    pe_spt.text = (
        f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_spout(True)\n"
        f"def onOnToOff(panelValue):\n    op('{ctrl_dat.path}').module.toggle_spout(False)\n"
    )

    btn_ndi = make_button(livebar, "btn_ndi", "NDI", w=52, h=24, order=3.3, toggle=True, val=0)
    pe_ndi = livebar.create(panelexecuteDAT, "pe_ndi")
    pe_ndi.par.panel = btn_ndi.path
    pe_ndi.par.offtoon = pe_ndi.par.ontooff = True
    pe_ndi.text = (
        f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_ndi(True)\n"
        f"def onOnToOff(panelValue):\n    op('{ctrl_dat.path}').module.toggle_ndi(False)\n"
    )

    btn_rec = make_button(livebar, "btn_rec", "● REC MP4", w=86, h=24, order=3.4, toggle=True, val=0, on_color="warning_red")
    pe_rec = livebar.create(panelexecuteDAT, "pe_rec")
    pe_rec.par.panel = btn_rec.path
    pe_rec.par.offtoon = pe_rec.par.ontooff = True
    pe_rec.text = (
        f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_record(True)\n"
        f"def onOnToOff(panelValue):\n    op('{ctrl_dat.path}').module.toggle_record(False)\n"
    )

    # ------------------------------------------------------------------
    # MAIN BODY (horizlr: Left Browser | Center Workspace | Right Side Panel)
    # ------------------------------------------------------------------
    ui_main = studio.create(containerCOMP, "ui_main")
    ui_main.par.w = 1640
    ui_main.par.h = 800
    ui_main.par.hmode = "fill"
    ui_main.par.vmode = "fill"
    ui_main.par.align = "horizlr"
    ui_main.par.alignorder = 1.0
    ui_main.par.bgalpha = 0.0

    # LEFT: BROWSER (520px)
    ui_browser = ui_main.create(containerCOMP, "ui_browser")
    ui_browser.par.w = 520
    ui_browser.par.h = 800
    ui_browser.par.vmode = "fill"
    ui_browser.par.align = "verttb"
    ui_browser.par.alignorder = 0.0
    set_bg_border(ui_browser, "panel_base", "outline_static")

    # Search & Filter Header (40px)
    b_head = ui_browser.create(containerCOMP, "browser_header")
    b_head.par.w = 540
    b_head.par.h = 40
    b_head.par.hmode = "fill"
    b_head.par.align = "horizlr"
    b_head.par.alignorder = 0.0
    set_bg_border(b_head, "panel_header", "outline_static")

    # Group Dropdown / Cycle
    dd_group = b_head.create(widgetCOMP, "dd_group") if hasattr(b_head, "widgetCOMP") else None
    # Use a reliable button + popMenu for Group filter so it never breaks across TD builds
    btn_grp = make_button(b_head, "btn_grp", "GROUP: ALL ▾", w=175, h=28, order=0.0)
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
        op('{btn_grp.path}').par.label = f"GROUP: {{g}} ▾"
        m.refresh_browser()
    op('/sys/TDTox/popMenu').Open(items=groups, callback=onSel)
"""

    # Search Field (editable textCOMP)
    fld_search = b_head.create(textCOMP, "fld_search")
    fld_search.par.w = 280
    fld_search.par.h = 28
    fld_search.par.alignorder = 1.0
    fld_search.par.text = ""
    fld_search.par.editmode = "editable"
    fld_search.par.placeholdertext = "Search 1,001 shaders..."
    fld_search.par.font = "Bahnschrift"
    fld_search.par.fontsize = 11
    fld_search.par.alignx = "left"
    fld_search.par.aligny = "center"
    fld_search.par.bgcolorr, fld_search.par.bgcolorg, fld_search.par.bgcolorb, fld_search.par.bgalpha = PALETTE["panel_bg"]
    fld_search.par.fontcolorr, fld_search.par.fontcolorg, fld_search.par.fontcolorb, fld_search.par.fontalpha = PALETTE["text_active"]
    fld_search.par.borderar, fld_search.par.borderag, fld_search.par.borderab, fld_search.par.borderaalpha = PALETTE["outline_active"]
    fld_search.par.leftborder = fld_search.par.rightborder = fld_search.par.topborder = fld_search.par.bottomborder = 1

    fld_cb = b_head.op("fld_search_callbacks")
    if fld_cb:
        fld_cb.text = (
            f"def onValueChange(comp, value, prevValue):\n"
            f"    op('{studio.path}').par.Query = value\n"
            f"    op('{studio.path}').par.Page = 0\n"
            f"    op('{ctrl_dat.path}').module.refresh_browser()\n"
        )

    btn_clr = make_button(b_head, "btn_clr", "CLR", w=55, h=28, order=2.0)
    pe_clr = b_head.create(panelexecuteDAT, "pe_clr")
    pe_clr.par.panel = btn_clr.path
    pe_clr.par.offtoon = True
    pe_clr.text = (
        f"def onOffToOn(panelValue):\n"
        f"    op('{fld_search.path}').par.text = ''\n"
        f"    op('{studio.path}').par.Query = ''\n"
        f"    op('{studio.path}').par.Group = 'ALL'\n"
        f"    op('{studio.path}').par.Page = 0\n"
        f"    op('{btn_grp.path}').par.label = 'GROUP: ALL ▾'\n"
        f"    op('{ctrl_dat.path}').module.refresh_browser()\n"
    )

    # Browser 3x4 Grid (12 cards)
    b_grid = ui_browser.create(containerCOMP, "browser_grid")
    b_grid.par.w = 540
    b_grid.par.h = 720
    b_grid.par.hmode = "fill"
    b_grid.par.vmode = "fill"
    b_grid.par.align = "gridrows"
    b_grid.par.alignmax = 3
    b_grid.par.alignorder = 1.0
    b_grid.par.bgalpha = 0.0

    for idx in range(12):
        card = b_grid.create(containerCOMP, f"card_{idx}")
        card.par.w = 170
        card.par.h = 175
        card.par.align = "verttb"
        card.par.alignorder = float(idx)
        set_bg_border(card, "panel_header", "outline_static")
        cpage = card.appendCustomPage("Card")
        cpage.appendStr("Shaderid", label="Shader ID")
        # Active card highlight (bright cyan border when selected)
        sel_expr = f"(me.par.Shaderid.eval() != '' and me.par.Shaderid.eval() == op('{studio.path}').par.Previewid.eval())"
        card.par.borderar.expr = f"0.0 if {sel_expr} else {PALETTE['outline_static'][0]}"
        card.par.borderag.expr = f"0.85 if {sel_expr} else {PALETTE['outline_static'][1]}"
        card.par.borderab.expr = f"0.95 if {sel_expr} else {PALETTE['outline_static'][2]}"
        card.par.borderaalpha.expr = f"1.0 if {sel_expr} else {PALETTE['outline_static'][3]}"
        card.par.leftborder.expr = f"2 if {sel_expr} else 1"
        card.par.rightborder.expr = f"2 if {sel_expr} else 1"
        card.par.topborder.expr = f"2 if {sel_expr} else 1"
        card.par.bottomborder.expr = f"2 if {sel_expr} else 1"

        img = card.create(moviefileinTOP, "thumb_img")
        img.par.play = True
        img.nodeX = -100
        img.nodeY = 0

        thumb_view = card.create(containerCOMP, "thumb_view")
        thumb_view.par.w = 174
        thumb_view.par.h = 125
        thumb_view.par.top = img.path
        thumb_view.par.topfill = "best"
        thumb_view.par.alignorder = 0.0
        thumb_view.par.clickthrough = True
        thumb_view.par.bgalpha = 1.0
        thumb_view.par.bgcolorr, thumb_view.par.bgcolorg, thumb_view.par.bgcolorb = (0.02, 0.025, 0.03)

        lt = make_label(card, "lbl_title", f"Shader {idx}", w=174, h=24, font_size=11,
                        color_key="text_active", bold=True, align_x="center", order=1.0)
        lt.par.clickthrough = True
        li = make_label(card, "lbl_id", "", w=174, h=20, font_size=9,
                        color_key="text_dim", align_x="center", order=2.0)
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
    b_foot.par.w = 540
    b_foot.par.h = 40
    b_foot.par.hmode = "fill"
    b_foot.par.align = "horizlr"
    b_foot.par.alignorder = 2.0
    set_bg_border(b_foot, "panel_header", "outline_static")

    btn_prev = make_button(b_foot, "btn_prev", "< PREV", w=90, h=28, order=0.0)
    pe_pv = b_foot.create(panelexecuteDAT, "pe_prev")
    pe_pv.par.panel = btn_prev.path
    pe_pv.par.offtoon = True
    pe_pv.text = (
        f"def onOffToOn(panelValue):\n"
        f"    op('{studio.path}').par.Page = max(0, int(op('{studio.path}').par.Page.eval()) - 1)\n"
        f"    op('{ctrl_dat.path}').module.refresh_browser()\n"
    )

    make_label(b_foot, "lbl_count", "0 shaders", w=340, h=40, font_size=11,
               color_key="text_static", align_x="center", order=1.0, stretch_w=True)

    btn_next = make_button(b_foot, "btn_next", "NEXT >", w=90, h=28, order=2.0)
    pe_nx = b_foot.create(panelexecuteDAT, "pe_next")
    pe_nx.par.panel = btn_next.path
    pe_nx.par.offtoon = True
    pe_nx.text = (
        f"def onOffToOn(panelValue):\n"
        f"    op('{studio.path}').par.Page = int(op('{studio.path}').par.Page.eval()) + 1\n"
        f"    op('{ctrl_dat.path}').module.refresh_browser()\n"
    )

    # ------------------------------------------------------------------
    # CENTER: WORKSPACE (Monitor + 4-Slot Scene Mixer)
    # ------------------------------------------------------------------
    ui_ws = ui_main.create(containerCOMP, "ui_workspace")
    ui_ws.par.w = 760
    ui_ws.par.h = 800
    ui_ws.par.hmode = "fill"
    ui_ws.par.vmode = "fill"
    ui_ws.par.align = "verttb"
    ui_ws.par.alignorder = 1.0
    set_bg_border(ui_ws, "panel_bg", "outline_static")

    # Monitor Bar
    mon_bar = ui_ws.create(containerCOMP, "mon_bar")
    mon_bar.par.w = 780
    mon_bar.par.h = 34
    mon_bar.par.hmode = "fill"
    mon_bar.par.align = "horizlr"
    mon_bar.par.alignorder = 0.0
    set_bg_border(mon_bar, "panel_header", "outline_static")

    make_label(mon_bar, "lbl_now", "  PREVIEW: Ready", w=340, h=34, font_size=11,
               color_key="text_active", bold=True, order=0.0, stretch_w=True)

    btn_fav = make_button(mon_bar, "btn_fav", "☆ FAV", w=68, h=24, order=0.5, toggle=True, val=0, on_color="solo_gold")
    pe_fv = mon_bar.create(panelexecuteDAT, "pe_fav")
    pe_fv.par.panel = btn_fav.path
    pe_fv.par.offtoon = True
    pe_fv.par.ontooff = True
    pe_fv.text = (
        f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_current_favorite()\n"
        f"def onOnToOff(panelValue):\n    op('{ctrl_dat.path}').module.toggle_current_favorite()\n"
    )

    btn_mode_prev = make_button(mon_bar, "btn_mode_prev", "VIEW PREVIEW", w=105, h=24, order=1.0)
    cond_p = f"op('{studio.path}').par.Monitormode.eval() == 'preview'"
    btn_mode_prev.par.bgcolorr.expr = f"{c_on[0]} if {cond_p} else {c_off[0]}"
    btn_mode_prev.par.bgcolorg.expr = f"{c_on[1]} if {cond_p} else {c_off[1]}"
    btn_mode_prev.par.bgcolorb.expr = f"{c_on[2]} if {cond_p} else {c_off[2]}"
    pe_mp = mon_bar.create(panelexecuteDAT, "pe_mp")
    pe_mp.par.panel = btn_mode_prev.path
    pe_mp.par.offtoon = True
    pe_mp.text = f"def onOffToOn(panelValue):\n    op('{studio.path}').par.Monitormode = 'preview'\n"

    btn_mode_mix = make_button(mon_bar, "btn_mode_mix", "VIEW SCENE MIX", w=115, h=24, order=2.0)
    cond_m = f"op('{studio.path}').par.Monitormode.eval() == 'mix'"
    btn_mode_mix.par.bgcolorr.expr = f"{c_on[0]} if {cond_m} else {c_off[0]}"
    btn_mode_mix.par.bgcolorg.expr = f"{c_on[1]} if {cond_m} else {c_off[1]}"
    btn_mode_mix.par.bgcolorb.expr = f"{c_on[2]} if {cond_m} else {c_off[2]}"
    pe_mm = mon_bar.create(panelexecuteDAT, "pe_mm")
    pe_mm.par.panel = btn_mode_mix.path
    pe_mm.par.offtoon = True
    pe_mm.text = f"def onOffToOn(panelValue):\n    op('{studio.path}').par.Monitormode = 'mix'\n"

    btn_rst_cam = make_button(mon_bar, "btn_rst_cam", "RESET CAM", w=85, h=24, order=3.0)
    pe_rc = mon_bar.create(panelexecuteDAT, "pe_rst_cam")
    pe_rc.par.panel = btn_rst_cam.path
    pe_rc.par.offtoon = True
    pe_rc.text = (
        f"def onOffToOn(panelValue):\n"
        f"    s = op('{studio.path}')\n"
        f"    s.par.Camyaw = 0.0\n"
        f"    s.par.Campitch = 0.0\n"
        f"    s.par.Camzoom = 1.0\n"
        f"    s.par.Mouseu = 0.5\n"
        f"    s.par.Mousev = 0.5\n"
    )

    # Monitor Viewport (Interactive Mouse Camera / iMouse)
    mon_view = ui_ws.create(containerCOMP, "mon_view")
    mon_view.par.w = 760
    mon_view.par.h = 540
    mon_view.par.hmode = "fill"
    mon_view.par.vmode = "fill"
    mon_view.par.top = engine.op("out_mon").path
    mon_view.par.topfill = "best"
    mon_view.par.alignorder = 1.0
    set_bg_border(mon_view, "panel_bg", "outline_static")

    pe_mouse = ui_ws.create(panelexecuteDAT, "pe_mon_mouse")
    pe_mouse.par.panel = mon_view.path
    pe_mouse.par.panelvalue = "select rselect"
    pe_mouse.par.offtoon = True
    pe_mouse.par.ontooff = True
    pe_mouse.par.whileon = True
    pe_mouse.text = f"""_last_u = None
_last_v = None

def onOffToOn(panelValue):
    global _last_u, _last_v
    mv = op('{mon_view.path}')
    s = op('{studio.path}')
    u = float(mv.panel.insideu)
    v = float(mv.panel.insidev)
    _last_u, _last_v = u, v
    s.par.Mouseu = u
    s.par.Mousev = v
    s.par.Clicku = u
    s.par.Clickv = v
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
    du = u - _last_u
    dv = v - _last_v
    _last_u, _last_v = u, v
    if abs(du) < 1e-5 and abs(dv) < 1e-5:
        return
    s.par.Mouseu = u
    s.par.Mousev = v
    if bool(mv.panel.rselect):
        s.par.Camzoom = max(0.25, min(3.5, float(s.par.Camzoom.eval()) - dv * 2.5))
    else:
        s.par.Camyaw = float(s.par.Camyaw.eval()) + du * 4.5
        s.par.Campitch = max(-1.4, min(1.4, float(s.par.Campitch.eval()) - dv * 3.0))

def onOnToOff(panelValue):
    global _last_u, _last_v
    _last_u = _last_v = None
    op('{studio.path}').par.Mousedown = False
"""

    # Mouse Wheel Zoom on Monitor Viewport
    pe_wheel = ui_ws.create(panelexecuteDAT, "pe_mon_wheel")
    pe_wheel.par.panel = mon_view.path
    pe_wheel.par.panelvalue = "wheel"
    pe_wheel.par.offtoon = False
    pe_wheel.par.ontooff = False
    pe_wheel.par.whileon = False
    pe_wheel.par.valuechange = True
    pe_wheel.text = f"""def onValueChange(panelValue):
    w = float(panelValue)
    if abs(w) < 1e-5:
        return
    s = op('{studio.path}')
    z = float(s.par.Camzoom.eval())
    factor = 0.88 if w > 0 else 1.13
    s.par.Camzoom = max(0.2, min(4.0, z * factor))
"""

    # 4-Slot Scene Mixer Panel
    mixer = ui_ws.create(containerCOMP, "mixer_panel")
    mixer.par.w = 780
    mixer.par.h = 176
    mixer.par.hmode = "fill"
    mixer.par.align = "verttb"
    mixer.par.alignorder = 2.0
    set_bg_border(mixer, "panel_base", "outline_static")

    make_label(mixer, "lbl_mix_hdr", "  SCENE COMPOSITOR SLOTS (Unused / Mix=0 Shaders Auto-Bypass to 0ms)",
               w=780, h=24, font_size=10, color_key="text_dim", bg_key="panel_header", order=0.0, stretch_w=True)

    for i in range(1, 5):
        row = mixer.create(containerCOMP, f"row_{i}")
        row.par.w = 780
        row.par.h = 36
        row.par.hmode = "fill"
        row.par.align = "horizlr"
        row.par.alignorder = float(i)
        set_bg_border(row, "panel_base", "outline_static")

        btn_pwr = make_button(row, "btn_pwr", "PWR", w=48, h=26, order=0.0, toggle=True, val=0,
                              on_color="button_on", off_color="button_off")
        pe_pw = row.create(panelexecuteDAT, "pe_pwr")
        pe_pw.par.panel = btn_pwr.path
        pe_pw.par.offtoon = True
        pe_pw.par.ontooff = True
        pe_pw.text = (
            f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.toggle_slot_power({i}, True)\n"
            f"def onOnToOff(panelValue):\n    op('{ctrl_dat.path}').module.toggle_slot_power({i}, False)\n"
        )

        btn_assign = make_button(row, "btn_assign", f"ASSIGN S{i}", w=82, h=26, order=1.0, off_color="button_accent")
        pe_as = row.create(panelexecuteDAT, "pe_assign")
        pe_as.par.panel = btn_assign.path
        pe_as.par.offtoon = True
        pe_as.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.assign_to_slot({i})\n"

        make_label(row, "lbl_slot_shader", f"S{i}: (empty)", w=230, h=36, font_size=11,
                   color_key="text_static", order=2.0, stretch_w=True)

        make_label(row, "lbl_mix", "MIX", w=30, h=36, font_size=10, color_key="text_dim", order=3.0)
        sld = row.create(sliderCOMP, "sld_mix")
        sld.par.w = 180
        sld.par.h = 22
        sld.par.alignorder = 4.0
        sld.par.value0 = 0.0
        sld.par.bgcolorr, sld.par.bgcolorg, sld.par.bgcolorb, sld.par.bgalpha = PALETTE["panel_bg"]
        pe_sl = row.create(panelexecuteDAT, "pe_mix")
        pe_sl.par.panel = sld.path
        pe_sl.par.offtoon = True
        pe_sl.par.ontooff = True
        pe_sl.par.whileon = True
        pe_sl.text = (
            f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.set_slot_mix({i}, op('{sld.path}/out1')[0].eval())\n"
            f"def whileOn(panelValue):\n    op('{ctrl_dat.path}').module.set_slot_mix({i}, op('{sld.path}/out1')[0].eval())\n"
            f"def onOnToOff(panelValue):\n    op('{ctrl_dat.path}').module.set_slot_mix({i}, op('{sld.path}/out1')[0].eval())\n"
        )

        btn_insp = make_button(row, "btn_insp", "EDIT PARS", w=80, h=26, order=5.0)
        pe_in = row.create(panelexecuteDAT, "pe_insp")
        pe_in.par.panel = btn_insp.path
        pe_in.par.offtoon = True
        pe_in.text = (
            f"def onOffToOn(panelValue):\n"
            f"    op('{ctrl_dat.path}').module.focus_inspector('{engine.path}/scene_{i}')\n"
        )

    # ------------------------------------------------------------------
    # RIGHT SIDE PANEL: SCENE & SHADER PARAMETER INSPECTOR (360px)
    # ------------------------------------------------------------------
    side = ui_main.create(containerCOMP, "ui_sidepanel")
    side.par.w = 360
    side.par.h = 800
    side.par.vmode = "fill"
    side.par.align = "verttb"
    side.par.alignorder = 2.0
    set_bg_border(side, "panel_base", "outline_static")

    side_hdr = side.create(containerCOMP, "side_header")
    side_hdr.par.w = 360
    side_hdr.par.h = 36
    side_hdr.par.hmode = "fill"
    side_hdr.par.align = "horizlr"
    side_hdr.par.alignorder = 0.0
    set_bg_border(side_hdr, "panel_header", "outline_static")

    make_label(side_hdr, "lbl_side_title", "  PARAMETERS", w=110, h=36, font_size=11,
               color_key="text_active", bold=True, order=0.0)

    for idx_t, (tlabel, tpath) in enumerate([
        ("PREV", slot_preview.path),
        ("S1", f"{engine.path}/scene_1"),
        ("S2", f"{engine.path}/scene_2"),
        ("S3", f"{engine.path}/scene_3"),
        ("S4", f"{engine.path}/scene_4"),
    ]):
        bt = make_button(side_hdr, f"btn_tgt_{idx_t}", tlabel, w=46, h=24, order=1.0 + idx_t * 0.1)
        cond_t = f"op('{side.path}/inspector') and op('{side.path}/inspector').par.op.eval() == '{tpath}'"
        bt.par.bgcolorr.expr = f"{c_on[0]} if {cond_t} else {c_off[0]}"
        bt.par.bgcolorg.expr = f"{c_on[1]} if {cond_t} else {c_off[1]}"
        bt.par.bgcolorb.expr = f"{c_on[2]} if {cond_t} else {c_off[2]}"
        pe_t = side_hdr.create(panelexecuteDAT, f"pe_tgt_{idx_t}")
        pe_t.par.panel = bt.path
        pe_t.par.offtoon = True
        pe_t.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.focus_inspector('{tpath}')\n"

    make_label(side, "side_info", "  SLOT_PREVIEW | Ready", w=360, h=30, font_size=10,
               color_key="outline_active", bg_key="panel_bg", bold=True, order=1.0, stretch_w=True)

    # Dynamic Universal Parameter Inspector
    insp = side.create(parameterCOMP, "inspector")
    insp.par.w = 360
    insp.par.h = 700
    insp.par.hmode = "fill"
    insp.par.vmode = "fill"
    insp.par.alignorder = 2.0
    insp.par.op = slot_preview.path
    insp.par.custom = True
    insp.par.builtin = False
    insp.par.separators = False
    insp.par.header = True
    insp.par.bgcolorr, insp.par.bgcolorg, insp.par.bgcolorb, insp.par.bgalpha = PALETTE["panel_base"]

    # Side Footer: EDIT GLSL + SAVE CUSTOM
    side_foot = side.create(containerCOMP, "side_footer")
    side_foot.par.w = 360
    side_foot.par.h = 34
    side_foot.par.hmode = "fill"
    side_foot.par.align = "horizlr"
    side_foot.par.alignorder = 3.0
    set_bg_border(side_foot, "panel_header", "outline_static")

    btn_ed = make_button(side_foot, "btn_edit_glsl", "EDIT GLSL", w=176, h=26, order=0.0)
    pe_ed = side_foot.create(panelexecuteDAT, "pe_edit_glsl")
    pe_ed.par.panel = btn_ed.path
    pe_ed.par.offtoon = True
    pe_ed.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.edit_active_glsl()\n"

    btn_sc = make_button(side_foot, "btn_save_custom", "SAVE CUSTOM", w=176, h=26, order=1.0, off_color="button_accent")
    pe_sc = side_foot.create(panelexecuteDAT, "pe_save_custom")
    pe_sc.par.panel = btn_sc.path
    pe_sc.par.offtoon = True
    pe_sc.text = f"def onOffToOn(panelValue):\n    op('{ctrl_dat.path}').module.save_active_as_custom()\n"

    # Initialize browser and audition first shader
    ctrl_dat.module.refresh_browser()
    ctrl_dat.module.audition_shader("mechanical/01")

    print("GLSL Studies Studio built successfully at", studio.path)


if __name__ == "__main__":
    build()
