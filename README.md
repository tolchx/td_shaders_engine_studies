# TouchDesigner GLSL Studies Engine (`td_shaders_engine_studies`)

Motor visual interactivo y estudio de composición en tiempo real para **TouchDesigner 2025+**, que migra e integra los **1,001 shaders procedurales** de [**gokayfem/glsl-studies**](https://github.com/gokayfem/glsl-studies) (**653 estudios** en 44 colecciones + **348 showcases** de *Shader Skills*) dentro de una interfaz oscura de alto rendimiento estilo **ProSlate Obsidian & Electric Cyan**, con **faders GLSL personalizados**, **optimización automática de FPS/VRAM**, **cámara interactiva con el mouse** y **extracción dinámica de parámetros propios de cada GLSL**.

---

## Interfaz ProSlate Studio (`1660 × 860`)

### Vista Principal — Browser de Estudios, Monitor Interactivo, Mixer GLSL e Inspector Dinámico
![GLSL Studies Studio — Vista Principal](docs/ui_studio_main.png)

### Colección `showcase_raymarch` — Miniaturas Pre-Renderizadas, Favoritos (`★ FAV`) y Uniforms Propios
![GLSL Studies Studio — Showcases Raymarch](docs/ui_showcases_raymarch.png)

---

## Arquitectura del Sistema

```mermaid
flowchart LR
    Repo["glsl-studies-repo\n(1,001 GLSL ES 3.00)"] --> Catalog["build_catalog.py\n→ catalog.json"]
    Catalog --> Transpiler["td_glsl_studies.py\nTranspiler GLSL 3.30+\n& Const Auto-Uniformizer"]
    Transpiler --> Preview["slot_preview\n(Audition + Mouse Orbit)"]
    Transpiler --> Mixer["4 Scene Slots\nscene_1 .. scene_4\n(Auto-Bypass + 2x2 VRAM Collapse)"]
    Mixer --> Comp["Composite Chain\n(swaporder + blend modes)"]
    Comp --> Out["/project1/glsl_studies_studio/out1"]
    Preview --> UI["ProSlate 3-Column UI\nBrowser | Monitor+Mixer | Side Inspector"]
    Comp --> UI
```

---

## Características Principales

### 1. Catálogo Completo de 1,001 Shaders + Browser Paginado
- **653 estudios** (`mechanical`, `sculpt`, `materials`, `fluids`, `liquids`, `fibres`, `terrain`, `vfx_realistic`, `volumes`, etc.) + **348 showcases** (`showcase_raymarch`, `showcase_architecture`, `showcase_water`, `showcase_noise`, etc.).
- **Grilla visual 3×4** con miniaturas `.jpg` locales para los **1,001 shaders** (653 del repositorio + 348 pre-renderizadas en `td_engine/showcase_thumbs/`).
- **Filtrado instantáneo:** por colección (`GROUP: ALL ▾`), búsqueda por texto en vivo y sistema persistente de **Favoritos (`★ FAV` / `★ FAVORITES`)** guardado en `td_engine/favorites.json`.
- **Resaltado visual activo:** borde cyan en la tarjeta seleccionada y estado visual en `RES SCALE`, `VIEW PREVIEW`/`VIEW SCENE MIX` y selector de slot del panel lateral.

### 2. Transpilador GLSL ES 3.00 → TouchDesigner GLSL 3.30+ y Parámetros Dinámicos
- Elimina directivas incompatibles (`#version 300 es`, `precision ...`) y mapea `uTime`, `uResolution`, `iTime`, `iResolution`, `iDate`, `iMouse`, `iChannel0..3` con **0 warnings** en TouchDesigner.
- Convierte `uniform int` / `uniform bool` a `uniform float` + macros para controlarlos directamente desde la secuencia `vec` de `glslmultiTOP`.
- **Extracción automática de parámetros por shader (`Const Auto-Uniformizer`):**
  - Promueve de forma *scope-safe* constantes `const float`, `const vec2`, `const vec3` (de nivel superior y locales seguras) y `#define` numéricos a **uniforms editables en tiempo real** sin colisionar con campos de `struct` ni variables locales.
  - La pestaña `Uniforms` del **Panel Lateral Derecho** se reconstruye dinámicamente para mostrar únicamente los parámetros útiles de cada shader (p. ej. `Roll`, `Camera`, `Target`, `Cutaway (uOpen)`, `Cam Mode`, `Light Mode`, `Exposure`, `Wind`, `Camera FOV`, etc.).
- **Pestaña `Color & Post` universal:** cada slot incluye `Hue Shift`, `Saturation`, `Contrast`, `Gamma` y `Brightness` (`hsvadjustTOP` + `levelTOP`), garantizando controles visuales modificables en el 100% de los shaders.

### 3. Cámara Interactiva con el Mouse (Órbita + Zoom)
En cualquier shader que exponga parámetros de cámara (`CAMERA`/`TARGET`, `CAM_POS`, `EYE`, `uCamPos`/`uCamTarget`, `uEye`/`uTarget` o `iMouse`):
- **Clic izquierdo + arrastrar sobre el monitor:** orbita la cámara 3D (`Camyaw`, `Campitch`) respetando automáticamente ejes Z-up (`CAMERA`) e Y-up (`uCamPos`/`uEye`), o envía `iMouse.xyzw` en showcases.
- **Rueda del mouse:** zoom suave (`Camzoom` de `0.2x` a `4.0x`).
- **Clic derecho mantenido + arrastrar vertical:** zoom continuo.
- **`RESET CAM`:** restaura la cámara al encuadre original.

### 4. Compositor de 4 Escenas y Exportación Independiente
- **4 Slots de Escena (`scene_1` .. `scene_4`):** cada uno con botón `PWR`, `ASSIGN S1..S4`, slider de mezcla `MIX`, `Blendmode` (`Over`, `Add`, `Screen`, `Multiply`, `Difference`), `Speed` y acceso directo al inspector (`EDIT PARS`).
- **Salida limpia:** `/project1/glsl_studies_studio/out1` lista para conectar a `windowCOMP`, `syphonspoutoutTOP`, `ndioutTOP` o cualquier red de TouchDesigner.
- **`+ SPAWN COMP`:** instancia el shader actual como un `baseCOMP` independiente en `/project1/scenes/<nombre>` para reutilizarlo fuera del estudio.

### 5. Optimización de FPS y Gestión de VRAM
- **Cero compilaciones al navegar:** el browser solo carga miniaturas `.jpg`; el GLSL solo se compila al hacer clic en un shader.
- **Auto-Off de shaders inactivos (`Autooff`):** cuando un slot tiene `Mix <= 0.001` o `PWR = OFF`, se activa `bypass = True` en toda su cadena (`glsl`, `hsv`, `lvl_post`, `out1`, `lvl_i`, `comp_i`) y la resolución del `glslmultiTOP` colapsa a `2×2` para liberar VRAM y reducir el consumo GPU a `0.00 ms`.
- **Auto-FPS Adaptativo (`AUTO FPS`):** monitorea `performCHOP['fps']` cada 30 frames y reduce progresivamente `Resscale` (`1.0x → 0.75x → 0.5x → 0.35x → 0.25x`) si los FPS bajan de `42 FPS`.
- **Botón `ALL OFF (FPS)` y `PREVIEW ON`:** apaga todos los shaders o la preview al instante mientras monitoreas `FPS`, `ms` y `% VRAM` en la barra superior.

### 6. Show en Vivo: Presets, Audio/LFO, OSC y Salida Pro (`ui_livebar`)
- **Portabilidad 100% Plug-and-Play:** Todas las rutas usan `Path(__file__).resolve().parent` y `project.folder`, funcionando al instante tras clonar el repo.
- **Banco de Presets (`P1..P6` + `SAVE P#`):** Guarda y recupera escenas completas (los 4 slots `S1..S4`, `Mix`, `Blendmode`, `Speed`, `Uniforms`, `Color & Post` y cámara) en `td_engine/presets.json` con **crossfade suave** (`Crossfadesec`).
- **Audio-Reactividad + LFO (`AUDIO`, `LFO`, `MOD PARS`):** Rack en `engine/audio_mod` (0 ms cuando está apagado) para modular `Camera Orbit (Yaw)`, `Hue Shift`, `Shader Speed` o `Cutaway (uOpen)`.
- **Puente OSC (`OSC :9000`):** Escucha `/mix1..4`, `/pwr1..4`, `/resscale`, `/camyaw`, `/camzoom` y `/preset` para controlar el estudio desde TouchOSC, Ableton o controladores externos.
- **Salida de Video y Grabación:**
  - `OUT WIN`: abre `out_mix` en ventana sin bordes para 2.º monitor o proyector.
  - `SPOUT` / `NDI`: salidas `TD_GLSL_Studies` (bypasseadas cuando están apagadas).
  - `● REC MP4`: graba clips MP4 con timestamp en `recordings/`.
- **Edición y Shaders Propios (`EDIT GLSL` / `SAVE CUSTOM`):** Abre el `.glsl` activo en tu editor externo o guarda variaciones dentro de `td_engine/custom_shaders/` (colección `custom`).

---

## Estructura del Repositorio

```text
td_shaders_engine_studies/
├── v1.15.toe                         # Proyecto TouchDesigner 2025+ listo para abrir (ProSlate UI)
├── docs/
│   ├── ui_studio_main.png            # Captura de la interfaz principal (estudios + mixer GLSL)
│   └── ui_showcases_raymarch.png     # Captura de showcases + favoritos + inspector dinámico
├── td_engine/
│   ├── build_catalog.py              # Indexa los 1,001 shaders → catalog.json
│   ├── td_glsl_studies.py            # Transpilador GLSL, extractor de uniforms, favoritos, presets y bypass VRAM
│   ├── build_td_studio.py            # Constructor procedural de /project1/glsl_studies_studio
│   ├── render_showcase_thumbs.py     # Generador batch de miniaturas 256×144 para los 348 showcases
│   ├── catalog.json                  # Metadatos indexados de los 1,001 shaders
│   ├── favorites.json                # Lista persistente de shaders favoritos
│   ├── presets.json                  # Banco de presets de escenas (P1..P6)
│   └── showcase_thumbs/              # 348 miniaturas .jpg cacheadas localmente
├── .gitignore
└── README.md
```

---

## Instalación y Uso

### Requisitos
- **TouchDesigner 2025.30000+** (probado en `2025.32460` sobre Windows 10/11).
- **Python 3.9+** y **Git** (solo para clonar el repositorio de shaders y regenerar el catálogo si se actualiza).

### Pasos
1. **Clona este repositorio:**
   ```bash
   git clone https://github.com/tolchx/td_shaders_engine_studies.git
   cd td_shaders_engine_studies
   ```

2. **Clona la librería upstream `gokayfem/glsl-studies` dentro de la carpeta `glsl-studies-repo/`:**
   ```bash
   git clone https://github.com/gokayfem/glsl-studies.git glsl-studies-repo
   ```
   *(Todas las rutas son 100% relativas a `project.folder` y `td_engine/`, no requiere editar ningún archivo).*

3. **Abre `v1.15.toe` en TouchDesigner** y haz clic derecho en `/project1/glsl_studies_studio` → **View...** (o `op('/project1/glsl_studies_studio').openViewer()`).

4. *(Opcional)* **Reconstruir la interfaz o regenerar catálogo / miniaturas:**
   ```bash
   python td_engine/build_catalog.py
   ```
   En el Textport de TouchDesigner:
   ```python
   import sys; sys.path.insert(0, r"RUTA/A/td_engine")
   import build_td_studio; build_td_studio.build()
   ```

---

## Créditos y Licencia

- **Shaders originales:** [**gokayfem/glsl-studies**](https://github.com/gokayfem/glsl-studies) y *Shader Skills* por **gokayfem** (Licencia MIT). Ver `credit.md` y `THIRD_PARTY_NOTICES.md` en el repositorio original.
- **Motor TouchDesigner, transpilador y ProSlate UI:** desarrollado por **tolchx** para TouchDesigner 2025+.
