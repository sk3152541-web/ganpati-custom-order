import streamlit as st
import streamlit.components.v1 as components
import sqlite3
import json
import base64
import pandas as pd
from datetime import datetime, date
from PIL import Image
import io
import os
import urllib.parse
from fpdf import FPDF
from streamlit_mic_recorder import mic_recorder

try:
    import pypdfium2 as pdfium
    HAS_PDFIUM = True
except Exception:
    HAS_PDFIUM = False

# --- PAGE CONFIG ---
st.set_page_config(page_title="Ganpati Textiles - Custom Order Entry", layout="wide")

# --- CUSTOM STYLING + WHATSAPP FULL-SCREEN CAMERA ---
st.markdown("""
    <style>
    .stApp { background-color: #d9e8f5; }
    div[data-testid="stForm"] {
        background-color: #b8d4ed;
        padding: 15px;
        border-radius: 8px;
        border: 2px solid #2b547e;
    }
    label, .stRadio label {
        font-weight: 700 !important;
        color: #0b2545 !important;
        font-size: 13px !important;
    }
    .section-bar {
        background-color: #1f4e78;
        color: white;
        padding: 5px 10px;
        font-weight: bold;
        border-radius: 4px;
        margin-bottom: 8px;
        font-size: 14px;
    }
    .start-gate-box {
        background-color: #eef6fc;
        border: 2px solid #1f4e78;
        padding: 10px 12px;
        border-radius: 6px;
        margin-bottom: 10px;
        color: #0b2545;
    }
    .preview-box {
        background-color: #ffffff;
        border: 2px solid #1f4e78;
        padding: 10px;
        border-radius: 6px;
        margin-bottom: 10px;
    }
    .summary-box {
        background-color: #eef6fc;
        border: 1px solid #2b547e;
        padding: 6px 10px;
        border-radius: 4px;
        font-size: 12px;
        color: #0b2545;
        margin-top: 6px;
    }
    .wa-cam-shell {
        background-color: #0b141a;
        border: 2px solid #1f4e78;
        border-radius: 14px;
        padding: 10px;
        color: #ffffff;
    }
    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.2rem !important;
            padding-right: 0.2rem !important;
            padding-top: 0.2rem !important;
            padding-bottom: 0.5rem !important;
            max-width: 100vw !important;
        }
        div[data-testid="stIFrame"] > iframe {
            width: 100% !important;
        }
    }
    </style>
""", unsafe_allow_html=True)

# --- LAPTOP KEYBOARD + MOBILE FLOATING REMOTE D-PAD (UP, DOWN, LEFT, RIGHT, OK) ---
components.html("""
<script>
(function() {
    const parentWin = window.parent;
    const doc = parentWin.document;

    function getNavigableFields() {
        const selector = [
            "input:not([type='hidden']):not([type='file']):not([disabled])",
            "textarea:not([disabled])",
            "select:not([disabled])"
        ].join(",");
        const all = Array.from(doc.querySelectorAll(selector));
        return all.filter(el => {
            if (el.closest("[data-testid='stSidebar']")) return false;
            if (el.closest("#ganpati-remote-pad")) return false;
            const rect = el.getBoundingClientRect();
            const style = parentWin.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== "none" && style.visibility !== "hidden";
        });
    }

    function focusField(target) {
        if (!target) return;
        target.scrollIntoView({ behavior: "smooth", block: "center" });
        target.focus();
        if (typeof target.select === "function" && target.tagName === "INPUT" && target.type === "text") {
            try { target.select(); } catch (e) {}
        }
    }

    function stepField(delta) {
        const fields = getNavigableFields();
        if (!fields.length) return;
        let active = doc.activeElement;
        if (!active || active.closest("#ganpati-remote-pad") || active.closest("[data-testid='stSidebar']")) {
            active = parentWin.__ganpatiLastFocusedField || null;
        }
        let idx = active ? fields.indexOf(active) : -1;
        if (idx === -1) {
            focusField(delta >= 0 ? fields[0] : fields[fields.length - 1]);
            return;
        }
        const nextIdx = Math.max(0, Math.min(fields.length - 1, idx + delta));
        focusField(fields[nextIdx]);
    }

    function moveCaretHorizontal(delta) {
        let active = doc.activeElement;
        if (!active || active.closest("#ganpati-remote-pad") || active.closest("[data-testid='stSidebar']")) {
            active = parentWin.__ganpatiLastFocusedField || null;
        }
        if (!active) {
            stepField(delta);
            return;
        }
        if ((active.tagName === "INPUT" && active.type === "text") || active.tagName === "TEXTAREA") {
            try {
                active.focus();
                const start = active.selectionStart ?? 0;
                const end = active.selectionEnd ?? 0;
                const len = active.value ? active.value.length : 0;
                const pos = Math.max(0, Math.min(len, (delta > 0 ? Math.max(start, end) + 1 : Math.min(start, end) - 1)));
                active.setSelectionRange(pos, pos);
                return;
            } catch (e) {}
        }
        stepField(delta);
    }

    if (!doc.__ganpatiFocusTrackerAttached) {
        doc.__ganpatiFocusTrackerAttached = true;
        doc.addEventListener("focusin", function(e) {
            const el = e.target;
            if (!el) return;
            if (el.closest("#ganpati-remote-pad") || el.closest("[data-testid='stSidebar']")) return;
            if (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT") {
                parentWin.__ganpatiLastFocusedField = el;
            }
        }, true);
    }

    if (!doc.__ganpatiKeyNavAttached) {
        doc.__ganpatiKeyNavAttached = true;
        doc.addEventListener("keydown", function(e) {
            const active = doc.activeElement;
            if (!active) return;
            if (active.closest("[data-testid='stSidebar']")) return;

            const isInput = active.tagName === "INPUT" || active.tagName === "TEXTAREA" || active.tagName === "SELECT";
            if (!isInput) return;

            if (e.key === "Tab") {
                return;
            }

            if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                e.stopPropagation();
                stepField(1);
                return;
            }

            if (e.key === "ArrowDown" || e.key === "ArrowUp") {
                if (active.tagName === "SELECT") return;
                e.preventDefault();
                e.stopPropagation();
                stepField(e.key === "ArrowDown" ? 1 : -1);
            }
        }, true);
    }

    function ensureRemotePad() {
        if (doc.getElementById("ganpati-remote-pad")) return;

        const styleEl = doc.createElement("style");
        styleEl.id = "ganpati-remote-style";
        styleEl.textContent = `
            #ganpati-remote-pad {
                position: fixed;
                right: 14px;
                bottom: 16px;
                z-index: 999999;
                background: rgba(15, 39, 68, 0.94);
                border: 2px solid #64b5f6;
                border-radius: 16px;
                padding: 8px;
                box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35);
                user-select: none;
                touch-action: manipulation;
            }
            .g-rem-top-bar {
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 6px;
                margin-bottom: 6px;
                color: #e3f2fd;
                font-size: 11px;
                font-weight: 700;
            }
            .g-rem-mini-btn {
                background: #2b547e;
                color: #ffffff;
                border: 1px solid #90caf9;
                border-radius: 6px;
                padding: 2px 7px;
                font-size: 11px;
                font-weight: 700;
                cursor: pointer;
            }
            .g-dpad-grid {
                display: grid;
                grid-template-columns: 44px 48px 44px;
                grid-template-rows: 42px 44px 42px;
                gap: 5px;
                align-items: center;
                justify-items: center;
            }
            .g-rem-btn {
                width: 100%;
                height: 100%;
                border-radius: 10px;
                border: 1px solid #90caf9;
                background: #1f4e78;
                color: #ffffff;
                font-size: 15px;
                font-weight: 800;
                cursor: pointer;
                display: flex;
                align-items: center;
                justify-content: center;
            }
            .g-rem-btn:active {
                background: #42a5f5;
                color: #0b2545;
                transform: scale(0.96);
            }
            .g-rem-ok {
                background: #2e7d32;
                border-color: #a5d6a7;
                font-size: 13px;
                letter-spacing: 0.5px;
            }
            .g-rem-ok:active {
                background: #66bb6a;
                color: #0b2545;
            }
            #ganpati-remote-restore {
                position: fixed;
                right: 14px;
                bottom: 16px;
                z-index: 999999;
                display: none;
                background: #1f4e78;
                color: #ffffff;
                border: 2px solid #90caf9;
                border-radius: 999px;
                padding: 8px 13px;
                font-size: 12px;
                font-weight: 800;
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
                cursor: pointer;
            }
        `;
        doc.head.appendChild(styleEl);

        const restoreBtn = doc.createElement("button");
        restoreBtn.id = "ganpati-remote-restore";
        restoreBtn.type = "button";
        restoreBtn.textContent = "Remote";

        const pad = doc.createElement("div");
        pad.id = "ganpati-remote-pad";
        pad.innerHTML = `
            <div class="g-rem-top-bar">
                <span>REMOTE</span>
                <button type="button" class="g-rem-mini-btn" id="gRemHide">Hide</button>
            </div>
            <div class="g-dpad-grid">
                <div></div>
                <button type="button" class="g-rem-btn" id="gRemUp" title="Previous Field">▲</button>
                <div></div>
                <button type="button" class="g-rem-btn" id="gRemLeft" title="Left / Prev">◀</button>
                <button type="button" class="g-rem-btn g-rem-ok" id="gRemOk" title="Next / Enter">OK</button>
                <button type="button" class="g-rem-btn" id="gRemRight" title="Right / Next">▶</button>
                <div></div>
                <button type="button" class="g-rem-btn" id="gRemDown" title="Next Field">▼</button>
                <div></div>
            </div>
        `;

        doc.body.appendChild(pad);
        doc.body.appendChild(restoreBtn);

        const bindFastPress = (el, handler) => {
            el.addEventListener("pointerdown", function(ev) {
                ev.preventDefault();
                ev.stopPropagation();
                handler();
            });
        };

        bindFastPress(doc.getElementById("gRemUp"), () => stepField(-1));
        bindFastPress(doc.getElementById("gRemDown"), () => stepField(1));
        bindFastPress(doc.getElementById("gRemLeft"), () => moveCaretHorizontal(-1));
        bindFastPress(doc.getElementById("gRemRight"), () => moveCaretHorizontal(1));
        bindFastPress(doc.getElementById("gRemOk"), () => stepField(1));

        doc.getElementById("gRemHide").addEventListener("click", function(ev) {
            ev.preventDefault();
            ev.stopPropagation();
            pad.style.display = "none";
            restoreBtn.style.display = "block";
        });

        restoreBtn.addEventListener("click", function(ev) {
            ev.preventDefault();
            ev.stopPropagation();
            pad.style.display = "block";
            restoreBtn.style.display = "none";
        });
    }

    ensureRemotePad();
    const observer = new MutationObserver(() => ensureRemotePad());
    observer.observe(doc.body, { childList: true, subtree: true });
})();
</script>
""", height=0)

# --- STORAGE SETUP (WORKS OFFLINE ON LAPTOP & ONLINE ON RENDER) ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "ganpati_custom_orders.db")
IMG_DIR = os.path.join(BASE_DIR, "order_images")
AUDIO_DIR = os.path.join(BASE_DIR, "order_audio")
VIDEO_DIR = os.path.join(BASE_DIR, "order_videos")
HEADS_CONFIG_FILE = os.path.join(BASE_DIR, "custom_item_heads.json")
MAX_PICS = 10
os.makedirs(IMG_DIR, exist_ok=True)
os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(VIDEO_DIR, exist_ok=True)

IS_CLOUD_HOST = bool(os.environ.get("RENDER") or os.environ.get("STREAMLIT_SHARING_MODE"))

def get_db_conn():
    return sqlite3.connect(DB_FILE, check_same_thread=False)

ITEMS_LIST = ["SHIRT", "SALWAR", "LEHENGA", "PANT", "CHOLI", "PAJAMI", "SHARARA", "GARARA"]

DEFAULT_HEADS_BY_ITEM = {
    "SHIRT": ["LENGTH", "CHEST", "WAIST", "HIP", "SLEEVES", "ARMHOLE", "NECK", "BACK NECK"],
    "SALWAR": ["LENGTH", "WAIST", "HIP", "BOTTOM", "MOHRI"],
    "LEHENGA": ["LENGTH", "WAIST", "HIP", "FLAIR"],
    "PANT": ["LENGTH", "WAIST", "HIP", "THIGH", "BOTTOM"],
    "CHOLI": ["LENGTH", "CHEST", "WAIST", "SHOULDER", "SLEEVES", "FRONT NECK", "BACK NECK"],
    "PAJAMI": ["LENGTH", "WAIST", "HIP", "BOTTOM"],
    "SHARARA": ["LENGTH", "WAIST", "HIP", "KNEE", "BOTTOM"],
    "GARARA": ["LENGTH", "WAIST", "HIP", "KNEE", "BOTTOM"],
}

def load_saved_heads_config():
    cfg = {k: list(v) for k, v in DEFAULT_HEADS_BY_ITEM.items()}
    if os.path.exists(HEADS_CONFIG_FILE):
        try:
            with open(HEADS_CONFIG_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            for k, v in loaded.items():
                if k in cfg and isinstance(v, list) and len(v) > 0:
                    cfg[k] = [str(x).strip().upper() for x in v if str(x).strip()]
        except Exception:
            pass
    return cfg

def save_heads_config(cfg):
    try:
        with open(HEADS_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        pass

def parse_dd_mm_yyyy(val_str):
    try:
        return datetime.strptime(str(val_str).strip(), "%d.%m.%Y").date()
    except Exception:
        return date.today()

def init_db():
    conn = get_db_conn()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_no TEXT,
        sub_no TEXT,
        cus_name TEXT,
        salesman_name TEXT,
        party_name TEXT,
        mobile_no TEXT,
        whatsapp_group TEXT,
        party_code TEXT,
        design_no TEXT,
        measure_option TEXT,
        order_date TEXT,
        party_dly_date TEXT,
        cus_dly_date TEXT,
        rate REAL,
        items_json TEXT,
        fabric TEXT,
        shirt_colour TEXT,
        upper_shade_no TEXT,
        upper_fabric_name TEXT,
        lower_option TEXT,
        lower_shade_no TEXT,
        lower_fabric_name TEXT,
        dupatta_colour TEXT,
        dupatta_fabric_name TEXT,
        remarks_json TEXT,
        status TEXT,
        img1 TEXT, img2 TEXT, img3 TEXT, img4 TEXT, img5 TEXT,
        img6 TEXT, img7 TEXT, img8 TEXT, img9 TEXT, img10 TEXT,
        audio_path TEXT,
        video_path TEXT
    )''')
    c.execute("PRAGMA table_info(orders)")
    existing_cols = {row[1] for row in c.fetchall()}
    extra_cols = {
        "video_path": "TEXT",
        "salesman_name": "TEXT",
        "upper_shade_no": "TEXT",
        "upper_fabric_name": "TEXT",
        "lower_shade_no": "TEXT",
        "lower_fabric_name": "TEXT",
        "dupatta_fabric_name": "TEXT",
    }
    for col_name, col_type in extra_cols.items():
        if col_name not in existing_cols:
            c.execute(f"ALTER TABLE orders ADD COLUMN {col_name} {col_type}")
    conn.commit()
    conn.close()

init_db()

# --- SESSION STATE ---
if "heads_config" not in st.session_state:
    st.session_state.heads_config = load_saved_heads_config()
if "pic_bytes_store" not in st.session_state:
    st.session_state.pic_bytes_store = {i: None for i in range(1, MAX_PICS + 1)}
if "freestyle_photos" not in st.session_state:
    st.session_state.freestyle_photos = []
if "freestyle_active" not in st.session_state:
    st.session_state.freestyle_active = False
if "active_photo_slot" not in st.session_state:
    st.session_state.active_photo_slot = 1
if "wa_cam_active" not in st.session_state:
    st.session_state.wa_cam_active = False
if "wa_gallery_active" not in st.session_state:
    st.session_state.wa_gallery_active = False
if "wa_draw_tool" not in st.session_state:
    st.session_state.wa_draw_tool = "text"
if "wa_spawn_tick" not in st.session_state:
    st.session_state.wa_spawn_tick = 0
if "wa_live_color" not in st.session_state:
    st.session_state.wa_live_color = "#D32F2F"
if "wa_box_color" not in st.session_state:
    st.session_state.wa_box_color = "#FFE047"
if "wa_bg_mode" not in st.session_state:
    st.session_state.wa_bg_mode = "solid"
if "wa_font_style" not in st.session_state:
    st.session_state.wa_font_style = "sans"
if "wa_text_format" not in st.session_state:
    st.session_state.wa_text_format = "bold"
if "wa_text_case" not in st.session_state:
    st.session_state.wa_text_case = "upper"
if "wa_pen_color" not in st.session_state:
    st.session_state.wa_pen_color = "#FF2E2E"
if "wa_history_tick" not in st.session_state:
    st.session_state.wa_history_tick = 0
if "selected_item" not in st.session_state:
    st.session_state.selected_item = "SHIRT"
if "item_measurements" not in st.session_state:
    st.session_state.item_measurements = {
        item: pd.DataFrame({
            "HEAD": st.session_state.heads_config[item],
            "SIZE": ["" for _ in st.session_state.heads_config[item]]
        })
        for item in ITEMS_LIST
    }
if "order_started" not in st.session_state:
    st.session_state.order_started = False
if "start_gate_error" not in st.session_state:
    st.session_state.start_gate_error = ""
if "show_pdf_preview" not in st.session_state:
    st.session_state.show_pdf_preview = False
if "editing_order_id" not in st.session_state:
    st.session_state.editing_order_id = None
if "loaded_video_path" not in st.session_state:
    st.session_state.loaded_video_path = ""
if "last_saved_order" not in st.session_state:
    st.session_state.last_saved_order = None
if "last_saved_imgs" not in st.session_state:
    st.session_state.last_saved_imgs = []
if "last_pdf_bytes" not in st.session_state:
    st.session_state.last_pdf_bytes = None

form_defaults = {
    "f_order_no": None,
    "f_sub_no": "1",
    "f_cus_name": "",
    "f_salesman_name": "",
    "f_party_name": "NBJ",
    "f_mobile_no": "",
    "f_whatsapp_group": "",
    "f_party_code": "303",
    "f_design_no": "AS PER PICTURE",
    "f_measure_option": "Ready Measurement",
    "f_order_date": date.today(),
    "f_party_dly_date": date.today(),
    "f_cus_dly_date": date.today(),
    "f_rate": 0.0,
    "f_status": "Yet to Order",
    "f_fabric": "",
    "f_shirt_colour": "",
    "f_upper_shade_no": "",
    "f_upper_fabric_name": "",
    "f_lower_option": "",
    "f_lower_shade_no": "",
    "f_lower_fabric_name": "",
    "f_dupatta_colour": "",
    "f_dupatta_fabric_name": "",
}
for k, v in form_defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

for idx_r in range(1, 11):
    rk = f"rem_{idx_r}"
    if rk not in st.session_state:
        st.session_state[rk] = ""

def get_next_order_no():
    conn = get_db_conn()
    c = conn.cursor()
    c.execute("SELECT MAX(CAST(order_no AS INTEGER)) FROM orders")
    res = c.fetchone()[0]
    conn.close()
    return str((res or 11487) + 1)

if st.session_state["f_order_no"] is None:
    st.session_state["f_order_no"] = get_next_order_no()

def build_item_summary_text(df):
    parts = []
    for _, r in df.iterrows():
        h = str(r.get("HEAD", "") or "").strip()
        s = str(r.get("SIZE", "") or "").strip()
        if h or s:
            short_h = h[0] if len(h) > 0 and h.upper() in ("LENGTH", "CHEST", "WAIST", "HIP") else h
            parts.append(f"{short_h}-{s}" if s else f"{short_h}-")
    return ", ".join(parts)

def reset_form_for_new_order():
    st.session_state.editing_order_id = None
    st.session_state.order_started = False
    st.session_state.start_gate_error = ""
    st.session_state.show_pdf_preview = False
    st.session_state.loaded_video_path = ""
    st.session_state.pic_bytes_store = {i: None for i in range(1, MAX_PICS + 1)}
    st.session_state.freestyle_photos = []
    st.session_state.freestyle_active = False
    st.session_state.active_photo_slot = 1
    st.session_state.wa_cam_active = False
    st.session_state.wa_gallery_active = False
    st.session_state.wa_draw_tool = "text"
    st.session_state.wa_spawn_tick = 0
    st.session_state.wa_live_color = "#D32F2F"
    st.session_state.wa_box_color = "#FFE047"
    st.session_state.wa_bg_mode = "solid"
    st.session_state.wa_font_style = "sans"
    st.session_state.wa_text_format = "bold"
    st.session_state.wa_text_case = "upper"
    st.session_state.wa_pen_color = "#FF2E2E"
    st.session_state.wa_history_tick += 1
    st.session_state.last_saved_order = None
    st.session_state.last_saved_imgs = []
    st.session_state.last_pdf_bytes = None
    st.session_state["f_order_no"] = get_next_order_no()
    st.session_state["f_sub_no"] = "1"
    st.session_state["f_cus_name"] = ""
    st.session_state["f_salesman_name"] = ""
    st.session_state["f_party_name"] = "NBJ"
    st.session_state["f_mobile_no"] = ""
    st.session_state["f_whatsapp_group"] = ""
    st.session_state["f_party_code"] = "303"
    st.session_state["f_design_no"] = "AS PER PICTURE"
    st.session_state["f_measure_option"] = "Ready Measurement"
    st.session_state["f_order_date"] = date.today()
    st.session_state["f_party_dly_date"] = date.today()
    st.session_state["f_cus_dly_date"] = date.today()
    st.session_state["f_rate"] = 0.0
    st.session_state["f_status"] = "Yet to Order"
    st.session_state["f_fabric"] = ""
    st.session_state["f_shirt_colour"] = ""
    st.session_state["f_upper_shade_no"] = ""
    st.session_state["f_upper_fabric_name"] = ""
    st.session_state["f_lower_option"] = ""
    st.session_state["f_lower_shade_no"] = ""
    st.session_state["f_lower_fabric_name"] = ""
    st.session_state["f_dupatta_colour"] = ""
    st.session_state["f_dupatta_fabric_name"] = ""
    for i in range(1, 11):
        st.session_state[f"rem_{i}"] = ""
    st.session_state.item_measurements = {
        item: pd.DataFrame({
            "HEAD": st.session_state.heads_config[item],
            "SIZE": ["" for _ in st.session_state.heads_config[item]]
        })
        for item in ITEMS_LIST
    }

def load_order_into_form(order_id):
    conn = get_db_conn()
    row = pd.read_sql_query("SELECT * FROM orders WHERE id = ?", conn, params=(int(order_id),))
    conn.close()
    if row.empty:
        return
    r = row.iloc[0]
    st.session_state.editing_order_id = int(r["id"])
    st.session_state["f_order_no"] = str(r.get("order_no") or "")
    st.session_state["f_sub_no"] = str(r.get("sub_no") or "1")
    st.session_state["f_cus_name"] = str(r.get("cus_name") or "")
    st.session_state["f_salesman_name"] = str(r.get("salesman_name") or "")
    st.session_state.order_started = bool(str(r.get("salesman_name") or "").strip())
    st.session_state.start_gate_error = ""
    st.session_state["f_party_name"] = str(r.get("party_name") or "")
    st.session_state["f_mobile_no"] = str(r.get("mobile_no") or "")
    st.session_state["f_whatsapp_group"] = str(r.get("whatsapp_group") or "")
    st.session_state["f_party_code"] = str(r.get("party_code") or "")
    st.session_state["f_design_no"] = str(r.get("design_no") or "")
    opt_val = str(r.get("measure_option") or "Ready Measurement")
    st.session_state["f_measure_option"] = opt_val if opt_val in ["Ready Measurement", "Body Measurement"] else "Ready Measurement"
    st.session_state["f_order_date"] = parse_dd_mm_yyyy(r.get("order_date"))
    st.session_state["f_party_dly_date"] = parse_dd_mm_yyyy(r.get("party_dly_date"))
    st.session_state["f_cus_dly_date"] = parse_dd_mm_yyyy(r.get("cus_dly_date"))
    try:
        st.session_state["f_rate"] = float(r.get("rate") or 0.0)
    except Exception:
        st.session_state["f_rate"] = 0.0
    st_val = str(r.get("status") or "Yet to Order")
    st.session_state["f_status"] = st_val if st_val in ["Yet to Order", "Ordered to Party", "In Stitching", "Ready", "Delivered"] else "Yet to Order"
    st.session_state["f_fabric"] = str(r.get("fabric") or "")
    st.session_state["f_shirt_colour"] = str(r.get("shirt_colour") or "")
    st.session_state["f_upper_shade_no"] = str(r.get("upper_shade_no") or "")
    st.session_state["f_upper_fabric_name"] = str(r.get("upper_fabric_name") or r.get("fabric") or "")
    st.session_state["f_lower_option"] = str(r.get("lower_option") or "")
    st.session_state["f_lower_shade_no"] = str(r.get("lower_shade_no") or "")
    st.session_state["f_lower_fabric_name"] = str(r.get("lower_fabric_name") or "")
    st.session_state["f_dupatta_colour"] = str(r.get("dupatta_colour") or "")
    st.session_state["f_dupatta_fabric_name"] = str(r.get("dupatta_fabric_name") or "")
    st.session_state.loaded_video_path = str(r.get("video_path") or "")

    for i in range(1, 11):
        st.session_state[f"rem_{i}"] = ""
    try:
        rem_s = pd.read_json(io.StringIO(str(r.get("remarks_json") or "{}")), typ="series").to_dict()
        for k, v in rem_s.items():
            if str(k) in [str(x) for x in range(1, 11)]:
                clean_v = "" if pd.isna(v) or str(v).strip().lower() in ("nan", "none") else str(v)
                st.session_state[f"rem_{k}"] = clean_v
    except Exception:
        pass

    fresh_meas = {
        item: pd.DataFrame({
            "HEAD": st.session_state.heads_config[item],
            "SIZE": ["" for _ in st.session_state.heads_config[item]]
        })
        for item in ITEMS_LIST
    }
    try:
        items_df = pd.read_json(io.StringIO(str(r.get("items_json") or "[]")))
        grouped = {}
        for _, ir in items_df.iterrows():
            itm_n = str(ir.get("ITEM") or "").strip().upper()
            h_n = str(ir.get("HEAD") or "").strip()
            s_n = str(ir.get("SIZE") or "").strip()
            if itm_n in ITEMS_LIST and (h_n or s_n):
                grouped.setdefault(itm_n, []).append({"HEAD": h_n, "SIZE": s_n})
        for itm_n, rows_list in grouped.items():
            if rows_list:
                fresh_meas[itm_n] = pd.DataFrame(rows_list)
    except Exception:
        pass
    st.session_state.item_measurements = fresh_meas

    st.session_state.pic_bytes_store = {i: None for i in range(1, MAX_PICS + 1)}
    for slot_i in range(1, MAX_PICS + 1):
        p_str = str(r.get(f"img{slot_i}") or "")
        if p_str and os.path.exists(p_str):
            try:
                with open(p_str, "rb") as imf:
                    st.session_state.pic_bytes_store[slot_i] = imf.read()
            except Exception:
                pass

# --- WHATSAPP PHOTO TRANSFORM HELPERS ---
def transform_wa_photo(raw_bytes, action):
    img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    if action == "rot90":
        img = img.rotate(-90, expand=True)
    elif action == "flip_h":
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    elif action == "crop_center":
        w, h = img.size
        cw, ch = int(w * 0.8), int(h * 0.8)
        left, top = (w - cw) // 2, (h - ch) // 2
        img = img.crop((left, top, left + cw, top + ch)).resize((w, h), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=False, compress_level=1)
    return buf.getvalue()

def encode_jpeg_b64(raw_bytes, max_w=700):
    img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    if img.width > max_w:
        ratio = max_w / float(img.width)
        img = img.resize((max_w, int(img.height * ratio)), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("ascii")

# --- GANPATI TEXTILES PDF GENERATOR & PREVIEW RENDERER ---
def safe_pdf_str(val):
    s = str(val or "")
    if s.strip().lower() in ("nan", "none"):
        return ""
    return s.encode("latin-1", "replace").decode("latin-1")

def extract_clean_remarks(remarks_raw):
    cleaned_list = []
    if isinstance(remarks_raw, dict):
        items_iter = remarks_raw.items()
    else:
        try:
            s_obj = pd.read_json(io.StringIO(str(remarks_raw or "{}")), typ="series")
            items_iter = s_obj.items()
        except Exception:
            items_iter = []
    for _, v in items_iter:
        if v is None or pd.isna(v):
            continue
        txt = str(v).strip()
        if txt and txt.lower() not in ("nan", "none", "nat"):
            cleaned_list.append(txt.upper())
    return cleaned_list

def generate_ganpati_pdf(data):
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()

    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 6, "GANPATI TEXTILES", ln=True, align="C")
    pdf.set_font("Arial", "B", 8)
    pdf.cell(0, 4.5, "17-18-19, M.B.D. MARKET, NEAR NAAZ SHOPPING CENTRE,", ln=True, align="C")
    pdf.cell(0, 4.5, "JALANDHAR", ln=True, align="C")
    pdf.ln(2)

    x0 = 10
    w_total = 190

    y_r1 = pdf.get_y()
    pdf.set_xy(x0, y_r1)
    pdf.cell(65, 6, "", 1)
    pdf.cell(60, 6, "", 1)
    pdf.cell(65, 6, "", 1, ln=True)

    pdf.set_xy(x0 + 1, y_r1 + 0.8)
    pdf.set_font("Arial", "", 8.5)
    pdf.write(4.5, "Order No  :  ")
    pdf.set_font("Arial", "B", 9.5)
    pdf.write(4.5, safe_pdf_str(f"{data['order_no']} / {data['sub_no']}"))

    pdf.set_xy(x0 + 66, y_r1 + 0.8)
    pdf.set_font("Arial", "", 8.5)
    pdf.write(4.5, "Date  :  ")
    pdf.set_font("Arial", "B", 9)
    pdf.write(4.5, safe_pdf_str(data["order_date"]))

    pdf.set_xy(x0 + 126, y_r1 + 0.8)
    pdf.set_font("Arial", "", 8.5)
    pdf.write(4.5, "Delivery Date  :  ")
    pdf.set_font("Arial", "B", 9)
    pdf.write(4.5, safe_pdf_str(data["cus_dly_date"]))
    pdf.set_y(y_r1 + 6)

    y_r2 = pdf.get_y()
    pdf.rect(x0, y_r2, 125, 22)
    pdf.rect(x0 + 125, y_r2, 65, 22)

    pdf.set_font("Arial", "", 8.5)
    pdf.set_xy(x0 + 1.5, y_r2 + 1.2)
    pdf.cell(28, 4.8, "Cus. Name  :", 0, 0)
    pdf.set_font("Arial", "B", 8.5)
    pdf.cell(93, 4.8, safe_pdf_str(data["cus_name"]), 0, 1)

    pdf.set_font("Arial", "", 8.5)
    pdf.set_xy(x0 + 1.5, y_r2 + 6.2)
    pdf.cell(28, 4.8, "Salesman   :", 0, 0)
    pdf.set_font("Arial", "B", 8.5)
    pdf.cell(93, 4.8, safe_pdf_str(data.get("salesman_name") or "-"), 0, 1)

    pdf.set_font("Arial", "", 8.5)
    pdf.set_xy(x0 + 1.5, y_r2 + 11.2)
    pdf.cell(28, 4.8, "Party Name :", 0, 0)
    pdf.set_font("Arial", "B", 8.5)
    pdf.cell(93, 4.8, safe_pdf_str(data["party_name"] or data["party_code"]), 0, 1)

    pdf.set_font("Arial", "", 8.5)
    pdf.set_xy(x0 + 1.5, y_r2 + 16.2)
    pdf.cell(28, 4.8, "Design No  :", 0, 0)
    pdf.set_font("Arial", "B", 8.5)
    pdf.cell(93, 4.8, safe_pdf_str(data["design_no"]), 0, 1)

    pdf.set_font("Arial", "B", 9.5)
    pdf.set_xy(x0 + 126, y_r2 + 8.5)
    pdf.cell(63, 5, safe_pdf_str(str(data["measure_option"]).upper()), 0, 1)
    pdf.set_y(y_r2 + 22)

    shirt_col_val = str(data.get("shirt_colour") or "").strip()
    upper_shade_val = str(data.get("upper_shade_no") or "").strip()
    upper_fab_val = str(data.get("upper_fabric_name") or data.get("fabric") or "").strip()

    lower_opt_val = str(data.get("lower_option") or "").strip()
    lower_shade_val = str(data.get("lower_shade_no") or "").strip()
    lower_fab_val = str(data.get("lower_fabric_name") or "").strip()

    dupatta_col_val = str(data.get("dupatta_colour") or "").strip()
    dupatta_fab_val = str(data.get("dupatta_fabric_name") or "").strip()

    lower_label_txt = lower_opt_val if lower_opt_val else "Lower"

    y_r3 = pdf.get_y()
    row_h3 = 6.2
    pdf.rect(x0, y_r3, 24, row_h3 * 3)
    pdf.rect(x0 + 24, y_r3, 101, row_h3)
    pdf.rect(x0 + 24, y_r3 + row_h3, 101, row_h3)
    pdf.rect(x0 + 24, y_r3 + row_h3 * 2, 101, row_h3)
    pdf.rect(x0 + 125, y_r3, 65, row_h3 * 3)

    pdf.set_font("Arial", "", 8.5)
    pdf.set_xy(x0 + 1.5, y_r3 + 6.5)
    pdf.cell(22, 5, "Colour of :-", 0, 0)

    fabric_val_x = x0 + 141.5
    fabric_val_w = 47.0

    pdf.set_xy(x0 + 25.5, y_r3 + 1.0)
    pdf.set_font("Arial", "", 8.5)
    pdf.cell(18, 4.5, "Shirt", 0, 0)
    pdf.cell(3, 4.5, ":", 0, 0)
    pdf.set_font("Arial", "B", 8.5)
    shirt_right_txt = shirt_col_val + (f"  (Shade {upper_shade_val})" if upper_shade_val else "")
    pdf.cell(78, 4.5, safe_pdf_str(shirt_right_txt), 0, 0)

    pdf.set_xy(x0 + 126.5, y_r3 + 1.0)
    pdf.set_font("Arial", "", 8.5)
    pdf.cell(14, 4.5, "Fabric :", 0, 0)
    pdf.set_xy(fabric_val_x, y_r3 + 1.0)
    pdf.set_font("Arial", "B", 8.5)
    pdf.cell(fabric_val_w, 4.5, safe_pdf_str(upper_fab_val), 0, 0, "L")

    pdf.set_xy(x0 + 25.5, y_r3 + row_h3 + 1.0)
    pdf.set_font("Arial", "", 8.5)
    pdf.cell(18, 4.5, safe_pdf_str(lower_label_txt[:12]), 0, 0)
    pdf.cell(3, 4.5, ":", 0, 0)
    pdf.set_font("Arial", "B", 8.5)
    lower_right_txt = (f"Shade {lower_shade_val}" if lower_shade_val else "")
    pdf.cell(78, 4.5, safe_pdf_str(lower_right_txt), 0, 0)

    pdf.set_xy(fabric_val_x, y_r3 + row_h3 + 1.0)
    pdf.set_font("Arial", "B", 8.5)
    pdf.cell(fabric_val_w, 4.5, safe_pdf_str(lower_fab_val), 0, 0, "L")

    pdf.set_xy(x0 + 25.5, y_r3 + row_h3 * 2 + 1.0)
    pdf.set_font("Arial", "", 8.5)
    pdf.cell(18, 4.5, "Dupatta", 0, 0)
    pdf.cell(3, 4.5, ":", 0, 0)
    pdf.set_font("Arial", "B", 8.5)
    pdf.cell(78, 4.5, safe_pdf_str(dupatta_col_val), 0, 0)

    pdf.set_xy(fabric_val_x, y_r3 + row_h3 * 2 + 1.0)
    pdf.set_font("Arial", "B", 8.5)
    pdf.cell(fabric_val_w, 4.5, safe_pdf_str(dupatta_fab_val), 0, 0, "L")

    pdf.set_y(y_r3 + row_h3 * 3)

    meas_dict = data.get("item_measurements_dict", {})
    active_items = []
    for itm in ITEMS_LIST:
        df_i = meas_dict.get(itm)
        if df_i is not None and not df_i.empty:
            valid_rows = [
                (str(r.get("HEAD", "") or "").strip(), str(r.get("SIZE", "") or "").strip())
                for _, r in df_i.iterrows()
                if str(r.get("HEAD", "") or "").strip() or str(r.get("SIZE", "") or "").strip()
            ]
            if any(s != "" for _, s in valid_rows):
                active_items.append((itm, valid_rows))

    if active_items:
        num_cols = max(3, len(active_items))
        col_w = w_total / num_cols
        max_rows = max(len(rows) for _, rows in active_items)
        y_m_start = pdf.get_y()
        block_h = max(24.0, 6.5 + max_rows * 5.0 + 2.0)

        for c_i in range(num_cols):
            bx = x0 + c_i * col_w
            pdf.rect(bx, y_m_start, col_w, block_h)
            pdf.line(bx, y_m_start + 6.0, bx + col_w, y_m_start + 6.0)
            if c_i < len(active_items):
                itm_name, rows_list = active_items[c_i]
                pdf.set_font("Arial", "B", 8.5)
                pdf.set_xy(bx, y_m_start + 1.0)
                pdf.cell(col_w, 4.5, safe_pdf_str(itm_name), 0, 1, "C")

                cur_y = y_m_start + 7.2
                for h_txt, s_txt in rows_list:
                    if s_txt:
                        pdf.set_font("Arial", "", 8.0)
                        pdf.set_xy(bx + 1.5, cur_y)
                        pdf.cell(col_w * 0.46, 4.5, safe_pdf_str(h_txt), 0, 0, "L")
                        pdf.set_font("Arial", "B", 8.0)
                        pdf.cell(col_w * 0.50, 4.5, safe_pdf_str(s_txt), 0, 1, "L")
                        cur_y += 4.8

        pdf.set_y(y_m_start + block_h)

    pdf.ln(2.5)
    pdf.set_font("Arial", "BU", 9.0)
    pdf.cell(0, 5.0, "Special Notes :-", ln=True)

    clean_notes = extract_clean_remarks(data.get("remarks_json"))
    if clean_notes:
        pdf.set_font("Arial", "B", 8.5)
        for idx_n, n_txt in enumerate(clean_notes, start=1):
            pdf.cell(0, 4.8, safe_pdf_str(f"    {idx_n}. {n_txt}"), ln=True)
    else:
        pdf.set_font("Arial", "", 8.5)
        pdf.cell(0, 4.8, "    -", ln=True)

    return bytes(pdf.output())

def render_pdf_preview_images(pdf_bytes):
    if not HAS_PDFIUM or not pdf_bytes:
        return []
    images = []
    try:
        doc = pdfium.PdfDocument(pdf_bytes)
        for page_idx in range(len(doc)):
            page = doc[page_idx]
            bitmap = page.render(scale=1.6)
            pil_img = bitmap.to_pil()
            images.append(pil_img)
    except Exception:
        return []
    return images

def build_group_caption_text(data):
    grp = data.get("whatsapp_group") or data.get("party_name") or data.get("party_code") or "Group"
    shirt_c = str(data.get("shirt_colour") or "").strip() or "-"
    shirt_f = str(data.get("upper_fabric_name") or data.get("fabric") or "").strip() or "-"
    lower_c = str(data.get("lower_option") or "").strip() or "-"
    lower_f = str(data.get("lower_fabric_name") or "").strip() or "-"
    dup_c = str(data.get("dupatta_colour") or "").strip() or "-"
    dup_f = str(data.get("dupatta_fabric_name") or "").strip() or "-"
    lines = [
        f"Group: {grp}",
        f"*GANPATI TEXTILES - ORDER #{data['order_no']} / {data['sub_no']}*",
        f"Date: {data['order_date']} | Delivery: {data['cus_dly_date']}",
        f"Salesman: {data.get('salesman_name') or '-'} | Customer: {data['cus_name'] or '-'}",
        f"Party: {data['party_name'] or data['party_code'] or '-'} | Design: {data['design_no'] or '-'}",
        f"Option: {data['measure_option']}",
        f"Shirt Colour: {shirt_c} | Shirt Fabric: {shirt_f}",
        f"Lower: {lower_c} | Lower Fabric: {lower_f}",
        f"Dupatta Colour: {dup_c} | Dupatta Fabric: {dup_f}",
        f"Status: {data['status']}",
    ]
    return "\n".join(lines)

def build_whatsapp_open_url(data):
    msg_text = build_group_caption_text(data)
    return f"https://wa.me/?text={urllib.parse.quote(msg_text)}"

def check_order_start_requirements(order_dt, salesman_str):
    today_dt = date.today()
    if order_dt != today_dt:
        return f"Order start karne ke liye Today Date ({today_dt.strftime('%d.%m.%Y')}) zaroori hai."
    if not str(salesman_str or "").strip():
        return "Order start karne ke liye Salesman Name compulsory hai."
    return ""

# --- SIDEBAR: ORDERS REGISTER, LOAD & REPLAY ---
st.sidebar.title("Orders Register")
st.sidebar.caption("Mode: Online + Offline Local DB (`ganpati_custom_orders.db`)")
if IS_CLOUD_HOST:
    st.sidebar.info("Online host par kaam karte waqt zaroori PDF aur images save karne ke baad download kar lein.")

conn = get_db_conn()
img_cols_sql = ", ".join([f"img{i}" for i in range(1, MAX_PICS + 1)])
all_orders = pd.read_sql_query(
    f"SELECT id, order_no, sub_no, cus_name, salesman_name, party_name, mobile_no, whatsapp_group, status, cus_dly_date, audio_path, video_path, {img_cols_sql} FROM orders ORDER BY id DESC",
    conn
)
conn.close()

status_filter = st.sidebar.selectbox(
    "Filter by Status",
    ["All", "Yet to Order", "Ordered to Party", "In Stitching", "Ready", "Delivered"]
)
search_q = st.sidebar.text_input("Search Order No / Name / Salesman / Group")

if not all_orders.empty:
    if status_filter != "All":
        all_orders = all_orders[all_orders['status'] == status_filter]
    if search_q:
        all_orders = all_orders[
            all_orders['order_no'].astype(str).str.contains(search_q, case=False, na=False) |
            all_orders['cus_name'].astype(str).str.contains(search_q, case=False, na=False) |
            all_orders['salesman_name'].astype(str).str.contains(search_q, case=False, na=False) |
            all_orders['whatsapp_group'].astype(str).str.contains(search_q, case=False, na=False)
        ]

if not all_orders.empty:
    st.sidebar.dataframe(all_orders[['order_no', 'cus_name', 'salesman_name', 'status']], use_container_width=True, hide_index=True)

    selected_id = st.sidebar.selectbox(
        "Select Saved Order",
        options=all_orders['id'].tolist(),
        format_func=lambda x: f"#{all_orders.loc[all_orders['id']==x, 'order_no'].values[0]} - {all_orders.loc[all_orders['id']==x, 'cus_name'].values[0]}"
    )
    if selected_id:
        sb_c1, sb_c2 = st.sidebar.columns(2)
        if sb_c1.button("Load / Edit", use_container_width=True):
            load_order_into_form(selected_id)
            st.rerun()
        if sb_c2.button("Delete", use_container_width=True):
            conn = get_db_conn()
            c = conn.cursor()
            c.execute("DELETE FROM orders WHERE id = ?", (int(selected_id),))
            conn.commit()
            conn.close()
            if st.session_state.editing_order_id == int(selected_id):
                reset_form_for_new_order()
            st.rerun()

        row_sel = all_orders[all_orders['id'] == selected_id].iloc[0]
        if row_sel.get('video_path') and os.path.exists(str(row_sel['video_path'])):
            st.sidebar.write("**Saved Order Video:**")
            st.sidebar.video(row_sel['video_path'])
        if row_sel.get('audio_path') and os.path.exists(str(row_sel['audio_path'])):
            st.sidebar.write("**Saved Voice Note:**")
            st.sidebar.audio(row_sel['audio_path'])
        saved_thumbs = [
            row_sel[f'img{i}'] for i in range(1, MAX_PICS + 1)
            if row_sel.get(f'img{i}') and os.path.exists(str(row_sel[f'img{i}']))
        ]
        if saved_thumbs:
            st.sidebar.write(f"**Saved Pictures ({len(saved_thumbs)}/{MAX_PICS}):**")
            st.sidebar.image(saved_thumbs, width=110)

# --- TOP BAR ---
edit_banner = f" - EDITING SAVED ORDER #{st.session_state.editing_order_id}" if st.session_state.editing_order_id else ""
st.markdown(f'<div class="section-bar">GANPATI TEXTILES - TAILORING & CUSTOM ORDER ENTRY{edit_banner}</div>', unsafe_allow_html=True)

# --- COMPULSORY ORDER START GATE (TODAY DATE + SALESMAN NAME AT ORDER START) ---
st.markdown('<div class="start-gate-box"><b>START ORDER CHECK (COMPULSORY AT ORDER START):</b> Today Date aur Salesman Name bharne ke baad hi order entry start hogi.</div>', unsafe_allow_html=True)
sg1, sg2, sg3, sg4 = st.columns([1.2, 1.6, 1.0, 1.2])
with sg1:
    start_order_date = st.date_input("TODAY DATE * :", format="DD.MM.YYYY", key="f_order_date")
with sg2:
    start_salesman_name = st.text_input("SALESMAN NAME * :", placeholder="Enter salesman name to start order", key="f_salesman_name")
with sg3:
    if start_order_date != date.today():
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Set Today Date", key="btn_fix_today", use_container_width=True):
            st.session_state["f_order_date"] = date.today()
            st.session_state.start_gate_error = ""
            st.rerun()
with sg4:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("Start Order", key="btn_start_order", type="primary", use_container_width=True):
        req_msg = check_order_start_requirements(start_order_date, start_salesman_name)
        if req_msg:
            st.session_state.order_started = False
            st.session_state.start_gate_error = req_msg
        else:
            st.session_state.order_started = True
            st.session_state.start_gate_error = ""
        st.rerun()

if st.session_state.start_gate_error:
    st.error(st.session_state.start_gate_error)

if start_order_date == date.today() and str(start_salesman_name or "").strip():
    st.session_state.order_started = True
    st.session_state.start_gate_error = ""
else:
    st.session_state.order_started = False

is_order_locked = not st.session_state.order_started
if is_order_locked:
    st.warning("Order abhi start nahi hua hai. Upar Today Date aur Salesman Name bhar kar 'Start Order' dabayein.")

order_date = start_order_date
salesman_name = start_salesman_name

st.markdown("---")

# --- ROW 1: ORDER & CUSTOMER DETAILS ---
c1, c2, c3, c4 = st.columns([1.25, 1.55, 1.3, 1.2])
with c1:
    sc1, sc2 = st.columns([2, 1])
    order_no = sc1.text_input("ORDER NO :", key="f_order_no", disabled=is_order_locked)
    sub_no = sc2.text_input("/", key="f_sub_no", disabled=is_order_locked)
    cus_name = st.text_input("CUS NAME :", key="f_cus_name", disabled=is_order_locked)
    mobile_no = st.text_input("MOBILE NO :", key="f_mobile_no", disabled=is_order_locked)

with c2:
    p_c1, p_c2 = st.columns([1, 1.3])
    party_code = p_c1.text_input("PARTY CODE :", key="f_party_code", disabled=is_order_locked)
    party_name = p_c2.text_input("PARTY NAME :", key="f_party_name", disabled=is_order_locked)
    whatsapp_group = st.text_input("WHATSAPP GROUP NAME :", placeholder="e.g. NBJ Orders / Ganpati Stitching", key="f_whatsapp_group", disabled=is_order_locked)
    design_no = st.text_input("DESIGN NO :", key="f_design_no", disabled=is_order_locked)
    measure_option = st.radio("OPTION :", ["Ready Measurement", "Body Measurement"], horizontal=True, key="f_measure_option", disabled=is_order_locked)

with c3:
    st.text_input("ACTIVE ORDER DATE :", value=order_date.strftime("%d.%m.%Y"), disabled=True)
    party_dly_date = st.date_input("PARTY DLY DATE :", format="DD.MM.YYYY", key="f_party_dly_date", disabled=is_order_locked)
    cus_dly_date = st.date_input("CUS. DLY DATE :", format="DD.MM.YYYY", key="f_cus_dly_date", disabled=is_order_locked)

with c4:
    rate = st.number_input("RATE :", min_value=0.0, step=50.0, format="%.2f", key="f_rate", disabled=is_order_locked)
    status = st.selectbox("STATUS :", ["Yet to Order", "Ordered to Party", "In Stitching", "Ready", "Delivered"], key="f_status", disabled=is_order_locked)

st.markdown("---")

# --- ROW 2: ITEM + HEAD + SIZE INPUTS (LEFT) | UPPER / LOWER / DUPATTA + REMARKS + AUDIO (RIGHT) ---
left_col, right_col = st.columns([1.5, 1.4])

def read_item_df_from_inputs(itm):
    base_df = st.session_state.item_measurements[itm]
    rows_out = []
    for r_i in range(len(base_df)):
        h_val = str(st.session_state.get(f"m_head_{itm}_{r_i}", base_df.iloc[r_i]["HEAD"]) or "").strip()
        s_val = str(st.session_state.get(f"m_size_{itm}_{r_i}", base_df.iloc[r_i]["SIZE"]) or "").strip()
        rows_out.append({"HEAD": h_val, "SIZE": s_val})
    return pd.DataFrame(rows_out) if rows_out else pd.DataFrame({"HEAD": [], "SIZE": []})

with left_col:
    st.markdown('<div class="section-bar">ITEM - HEAD - SIZE (REMOTE / ENTER / UP / DOWN SE SEEDHA NEXT BOX)</div>', unsafe_allow_html=True)

    m_col_item, m_col_grid = st.columns([0.85, 2.35])

    with m_col_item:
        st.caption("Select Item:")
        for itm in ITEMS_LIST:
            df_tmp = read_item_df_from_inputs(itm)
            has_data = any(str(v).strip() != "" for v in df_tmp["SIZE"]) if not df_tmp.empty else False
            badge = " [OK]" if has_data else ""
            btn_type = "primary" if st.session_state.selected_item == itm else "secondary"
            if st.button(f"{itm}{badge}", key=f"btn_item_{itm}", use_container_width=True, type=btn_type, disabled=is_order_locked):
                st.session_state.item_measurements[st.session_state.selected_item] = read_item_df_from_inputs(st.session_state.selected_item)
                st.session_state.selected_item = itm
                st.rerun()

    with m_col_grid:
        active_item = st.session_state.selected_item
        st.markdown(f"**Selected Item: `{active_item}`**")
        cur_df = st.session_state.item_measurements[active_item].reset_index(drop=True)

        hdr_c1, hdr_c2 = st.columns([1.15, 1.15])
        hdr_c1.markdown("**HEAD**")
        hdr_c2.markdown("**SIZE**")

        for r_i in range(len(cur_df)):
            def_h = str(cur_df.loc[r_i, "HEAD"] or "")
            def_s = str(cur_df.loc[r_i, "SIZE"] or "")
            h_key = f"m_head_{active_item}_{r_i}"
            s_key = f"m_size_{active_item}_{r_i}"
            if h_key not in st.session_state:
                st.session_state[h_key] = def_h
            if s_key not in st.session_state:
                st.session_state[s_key] = def_s

            rc1, rc2 = st.columns([1.15, 1.15])
            rc1.text_input(
                f"Head {r_i+1}",
                key=h_key,
                label_visibility="collapsed",
                disabled=is_order_locked
            )
            rc2.text_input(
                f"Size {r_i+1}",
                key=s_key,
                placeholder="Size",
                label_visibility="collapsed",
                disabled=is_order_locked
            )

        act_m1, act_m2 = st.columns(2)
        if act_m1.button("+ Add Head Row", key=f"add_head_row_{active_item}", use_container_width=True, disabled=is_order_locked):
            synced = read_item_df_from_inputs(active_item)
            new_idx = len(synced)
            synced = pd.concat([synced, pd.DataFrame([{"HEAD": "", "SIZE": ""}])], ignore_index=True)
            st.session_state.item_measurements[active_item] = synced
            st.session_state[f"m_head_{active_item}_{new_idx}"] = ""
            st.session_state[f"m_size_{active_item}_{new_idx}"] = ""
            st.rerun()

        if act_m2.button(f"Save {active_item} Heads Default", key=f"save_def_heads_{active_item}", use_container_width=True, disabled=is_order_locked):
            synced = read_item_df_from_inputs(active_item)
            st.session_state.item_measurements[active_item] = synced
            new_heads = [str(x).strip().upper() for x in synced["HEAD"] if str(x).strip()]
            if new_heads:
                st.session_state.heads_config[active_item] = new_heads
                save_heads_config(st.session_state.heads_config)
                st.success(f"Default HEADs saved for {active_item}!")

        live_active_df = read_item_df_from_inputs(active_item)
        summary_now = build_item_summary_text(live_active_df)
        st.markdown(
            f'<div class="summary-box"><b>{active_item} Summary:</b> {summary_now if summary_now else "Fill SIZE values to generate summary"}</div>',
            unsafe_allow_html=True
        )

    filled_overview = []
    for itm in ITEMS_LIST:
        df_check = read_item_df_from_inputs(itm)
        s_txt = build_item_summary_text(df_check)
        if s_txt:
            filled_overview.append(f"- **{itm}:** {s_txt}")
    if filled_overview:
        st.markdown("**Entered Measurements Overview:**")
        st.markdown("<br>".join(filled_overview), unsafe_allow_html=True)

with right_col:
    box1, box2, box3 = st.columns([1.25, 1.15, 1.1])

    with box1:
        shirt_colour = st.text_input("SHIRT COLOUR :", placeholder="Upper item name", key="f_shirt_colour", disabled=is_order_locked)
        upper_shade_no = st.text_input("UPPER SHADE NO :", placeholder="Upper item shade no", key="f_upper_shade_no", disabled=is_order_locked)
        upper_fabric_name = st.text_input("FABRIC :", placeholder="Upper item fabric name", key="f_upper_fabric_name", disabled=is_order_locked)

    with box2:
        lower_option = st.text_input("LOWER OPTION :", placeholder="Lower item name", key="f_lower_option", disabled=is_order_locked)
        lower_shade_no = st.text_input("LOWER SHADE NO :", placeholder="Lower item shade no", key="f_lower_shade_no", disabled=is_order_locked)
        lower_fabric_name = st.text_input("LOWER FABRIC :", placeholder="Lower item fabric name", key="f_lower_fabric_name", disabled=is_order_locked)

    with box3:
        dupatta_colour = st.text_input("DUPATTA COLOUR :", placeholder="Dupatta colour", key="f_dupatta_colour", disabled=is_order_locked)
        dupatta_fabric_name = st.text_input("DUPATTA FABRIC :", placeholder="Dupatta fabric name", key="f_dupatta_fabric_name", disabled=is_order_locked)

    fabric = upper_fabric_name

    st.markdown('<div class="section-bar">SPECIAL NOTES / REMARKS (1 - 10)</div>', unsafe_allow_html=True)
    r_col1, r_col2 = st.columns(2)
    remarks_dict = {}
    with r_col1:
        for i in range(1, 6):
            remarks_dict[str(i)] = st.text_input(f"{i}.", key=f"rem_{i}", label_visibility="collapsed", placeholder=f"Note {i}", disabled=is_order_locked)
    with r_col2:
        for i in range(6, 11):
            remarks_dict[str(i)] = st.text_input(f"{i}.", key=f"rem_{i}", label_visibility="collapsed", placeholder=f"Note {i}", disabled=is_order_locked)

    st.markdown('<div class="section-bar">VOICE / AUDIO INSTRUCTION RECORDING</div>', unsafe_allow_html=True)
    audio_out = mic_recorder(
        start_prompt="Start Recording",
        stop_prompt="Stop Recording",
        just_once=False,
        use_container_width=True,
        key="order_mic_recorder"
    )
    saved_audio_path = ""
    if audio_out and audio_out.get("bytes") and not is_order_locked:
        saved_audio_path = os.path.join(AUDIO_DIR, f"{order_no}_{sub_no}_voice.wav")
        with open(saved_audio_path, "wb") as af:
            af.write(audio_out["bytes"])
        st.audio(audio_out["bytes"], format="audio/wav")
        st.caption(f"Saved audio: {saved_audio_path}")

st.markdown("---")

# --- DEDICATED VIDEO SECTION (LIVE CAMERA RECORD + UPLOAD) ---
st.markdown('<div class="section-bar">ORDER VIDEO - LIVE CAMERA RECORD & UPLOAD</div>', unsafe_allow_html=True)
vid_left, vid_right = st.columns([1.4, 1.2])

with vid_left:
    st.markdown("**Live Video Recording (Usi waqt design/measurement ki live video banayein):**")
    live_vid_html = f"""
    <div style="background:#eef6fc;border:1px solid #2b547e;border-radius:6px;padding:10px;">
        <video id="livePreview" autoplay playsinline muted style="width:100%;max-height:230px;background:#000;border-radius:4px;"></video>
        <div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap;">
            <button type="button" id="btnStartCam" style="padding:6px 12px;background:#1f4e78;color:#fff;border:none;border-radius:4px;cursor:pointer;font-weight:bold;">Open Camera</button>
            <button type="button" id="btnRecStart" disabled style="padding:6px 12px;background:#c62828;color:#fff;border:none;border-radius:4px;cursor:pointer;font-weight:bold;">Record Live Video</button>
            <button type="button" id="btnRecStop" disabled style="padding:6px 12px;background:#455a64;color:#fff;border:none;border-radius:4px;cursor:pointer;font-weight:bold;">Stop & Download</button>
        </div>
        <div id="vidStatus" style="margin-top:6px;font-size:12px;color:#0b2545;font-weight:600;">Camera band hai. Pehle Open Camera dabayein.</div>
        <a id="dlRecordedLink" style="display:none;margin-top:6px;font-size:12px;color:#1b5e20;font-weight:bold;">Save Recorded Video File</a>
    </div>
    <script>
    let streamRef = null;
    let recorderRef = null;
    let chunksRef = [];

    const videoEl = document.getElementById("livePreview");
    const btnOpen = document.getElementById("btnStartCam");
    const btnRec = document.getElementById("btnRecStart");
    const btnStop = document.getElementById("btnRecStop");
    const statusEl = document.getElementById("vidStatus");
    const dlLink = document.getElementById("dlRecordedLink");

    btnOpen.onclick = async () => {{
        try {{
            streamRef = await navigator.mediaDevices.getUserMedia({{
                video: {{ facingMode: "environment" }},
                audio: true
            }});
            videoEl.srcObject = streamRef;
            btnRec.disabled = false;
            statusEl.innerText = "Camera chalu hai. 'Record Live Video' dabayein.";
        }} catch (err) {{
            statusEl.innerText = "Camera permission/error: " + err.message;
        }}
    }};

    btnRec.onclick = () => {{
        if (!streamRef) return;
        chunksRef = [];
        const options = MediaRecorder.isTypeSupported("video/webm;codecs=vp8,opus")
            ? {{ mimeType: "video/webm;codecs=vp8,opus" }}
            : {{}};
        recorderRef = new MediaRecorder(streamRef, options);
        recorderRef.ondataavailable = (e) => {{
            if (e.data && e.data.size > 0) chunksRef.push(e.data);
        }};
        recorderRef.onstop = () => {{
            const blob = new Blob(chunksRef, {{ type: "video/webm" }});
            const url = URL.createObjectURL(blob);
            dlLink.href = url;
            dlLink.download = "Order_{order_no}_{sub_no}_live_video.webm";
            dlLink.style.display = "inline-block";
            dlLink.innerText = "Recorded Video Download Karein (phir right side se Upload karein)";
            statusEl.innerText = "Recording ruk gayi. File download karke right side mein upload karein.";
        }};
        recorderRef.start();
        btnRec.disabled = true;
        btnStop.disabled = false;
        statusEl.innerText = "Live recording chal rahi hai...";
    }};

    btnStop.onclick = () => {{
        if (recorderRef && recorderRef.state !== "inactive") {{
            recorderRef.stop();
        }}
        btnRec.disabled = false;
        btnStop.disabled = true;
    }};
    </script>
    """
    components.html(live_vid_html, height=325)

with vid_right:
    st.markdown("**Attach / Upload Video File (Live recorded ya gallery ki video yahan lagayein):**")
    up_video = st.file_uploader(
        "Select Video (WEBM, MP4, MOV, AVI, MKV)",
        type=["webm", "mp4", "mov", "avi", "mkv"],
        key="order_video_uploader",
        disabled=is_order_locked
    )
    active_video_path = st.session_state.loaded_video_path or ""
    if up_video is not None and not is_order_locked:
        ext = os.path.splitext(up_video.name)[1].lower() or ".mp4"
        save_vid_path = os.path.join(VIDEO_DIR, f"{order_no}_{sub_no}_video{ext}")
        with open(save_vid_path, "wb") as vf:
            vf.write(up_video.getvalue())
        active_video_path = save_vid_path
        st.session_state.loaded_video_path = save_vid_path

    if active_video_path and os.path.exists(active_video_path):
        st.video(active_video_path)
        st.caption(f"Saved video: {active_video_path}")

st.markdown("---")

# --- WHATSAPP FULL-SCREEN CAMERA (NO PAGE RELOAD, NO SALESMAN RESET) ---
added_count = sum(1 for v in st.session_state.pic_bytes_store.values() if v is not None)
cur_slot = st.session_state.active_photo_slot
if cur_slot not in range(1, MAX_PICS + 1):
    cur_slot = 1
    st.session_state.active_photo_slot = 1

cur_tool = st.session_state.wa_draw_tool
is_fs_mode = bool(st.session_state.freestyle_active)

st.markdown(
    f'<div class="section-bar">WHATSAPP CAMERA, ZOOM (0.5x-3x), Aa TEXT & PEN ({added_count}/{MAX_PICS} PHOTOS - SLOT #{cur_slot})</div>',
    unsafe_allow_html=True
)

if is_order_locked:
    st.info("Order start karne ke baad camera aur photo editor open ho jayega.")
else:
    st.markdown('<div class="wa-cam-shell">', unsafe_allow_html=True)

    st.markdown('<div class="wa-compact-bar">', unsafe_allow_html=True)
    tb1, tb2, tb3, tb4, tb5, tb6, tb7, tb8 = st.columns([0.95, 0.9, 1.0, 0.9, 0.85, 0.9, 0.7, 0.7])
    if tb1.button("📷 Cam", key="wa_bar_cam", use_container_width=True, type="primary" if st.session_state.wa_cam_active else "secondary"):
        st.session_state.wa_cam_active = not st.session_state.wa_cam_active
        if st.session_state.wa_cam_active:
            st.session_state.wa_gallery_active = False
        st.rerun()

    if tb2.button("📁 Pic", key="wa_bar_gal", use_container_width=True, type="primary" if st.session_state.wa_gallery_active else "secondary"):
        st.session_state.wa_gallery_active = not st.session_state.wa_gallery_active
        if st.session_state.wa_gallery_active:
            st.session_state.wa_cam_active = False
        st.rerun()

    if tb3.button("Aa Text", key="wa_bar_txt_icon", use_container_width=True, type="primary" if cur_tool == "text" else "secondary"):
        st.session_state.wa_draw_tool = "text"
        st.session_state.wa_spawn_tick = int(st.session_state.wa_spawn_tick) + 1
        st.rerun()

    if tb4.button("🧩 FreeStyle", key="wa_bar_fs", use_container_width=True, type="primary" if is_fs_mode else "secondary"):
        st.session_state.freestyle_active = not is_fs_mode
        if st.session_state.freestyle_active and not st.session_state.freestyle_photos:
            existing_p = [v for v in st.session_state.pic_bytes_store.values() if v is not None]
            st.session_state.freestyle_photos = existing_p[:6]
        st.rerun()

    if tb5.button("✏️ Pen", key="wa_bar_pen", use_container_width=True, type="primary" if cur_tool == "pen" else "secondary"):
        st.session_state.wa_draw_tool = "text" if cur_tool == "pen" else "pen"
        st.rerun()

    if tb6.button("🧽 Eraser", key="wa_bar_ers", use_container_width=True, type="primary" if cur_tool == "eraser" else "secondary"):
        st.session_state.wa_draw_tool = "text" if cur_tool == "eraser" else "eraser"
        st.rerun()

    undo_clicked = tb7.button("↩️", key="wa_bar_undo", help="Undo", use_container_width=True)
    redo_clicked = tb8.button("↪️", key="wa_bar_redo", help="Redo", use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # Full-screen WhatsApp camera overlay without page reload
    if st.session_state.wa_cam_active:
        wa_full_cam_html = f"""
        <div id="waFullCamOverlay" style="position:fixed;inset:0;width:100vw;height:100dvh;z-index:999995;background:#000000;display:flex;flex-direction:column;justify-content:space-between;overflow:hidden;font-family:sans-serif;">
            <div style="display:flex;justify-content:space-between;align-items:center;padding:10px 14px;background:rgba(0,0,0,0.65);z-index:5;">
                <button type="button" id="waCamCloseBtn" style="width:38px;height:38px;border-radius:50%;border:none;background:rgba(255,255,255,0.22);color:#fff;font-size:18px;font-weight:bold;cursor:pointer;">✕</button>
                <span id="waCamTopLabel" style="color:#fff;font-size:13px;font-weight:700;">Slot #{cur_slot}</span>
                <div style="width:38px;"></div>
            </div>

            <div style="position:relative;flex:1 1 auto;width:100%;height:100%;overflow:hidden;background:#000;display:flex;align-items:center;justify-content:center;">
                <video id="waCamVideo" autoplay playsinline muted style="width:100%;height:100%;object-fit:cover;transform:scale(1);transform-origin:center center;transition:transform 0.15s ease;"></video>
                <canvas id="waSnapCanvas" style="display:none;"></canvas>
                <div id="waCamErrMsg" style="position:absolute;color:#fff;padding:16px;text-align:center;font-size:13px;"></div>
            </div>

            <div style="background:rgba(0,0,0,0.82);padding:10px 12px 18px 12px;z-index:5;">
                <div style="display:flex;justify-content:center;gap:8px;margin-bottom:12px;">
                    <button type="button" class="wa-zoom-btn" data-z="0.5" style="padding:5px 10px;border-radius:999px;border:none;background:rgba(255,255,255,0.18);color:#fff;font-size:12px;font-weight:700;cursor:pointer;">0.5x</button>
                    <button type="button" class="wa-zoom-btn" data-z="1.0" style="padding:5px 11px;border-radius:999px;border:none;background:#ffd54f;color:#000;font-size:12px;font-weight:800;cursor:pointer;">1x</button>
                    <button type="button" class="wa-zoom-btn" data-z="2.0" style="padding:5px 10px;border-radius:999px;border:none;background:rgba(255,255,255,0.18);color:#fff;font-size:12px;font-weight:700;cursor:pointer;">2x</button>
                    <button type="button" class="wa-zoom-btn" data-z="3.0" style="padding:5px 10px;border-radius:999px;border:none;background:rgba(255,255,255,0.18);color:#fff;font-size:12px;font-weight:700;cursor:pointer;">3x</button>
                </div>

                <div style="display:flex;justify-content:space-around;align-items:center;">
                    <button type="button" id="waOpenGalFromCam" style="width:46px;height:46px;border-radius:50%;border:none;background:rgba(255,255,255,0.2);color:#fff;font-size:18px;cursor:pointer;">🖼</button>
                    <button type="button" id="waShutterBtn" style="width:68px;height:68px;border-radius:50%;border:4px solid #fff;background:#ffffff;cursor:pointer;box-shadow:0 0 0 2px rgba(255,255,255,0.4);"></button>
                    <button type="button" id="waFlipCamBtn" style="width:46px;height:46px;border-radius:50%;border:none;background:rgba(255,255,255,0.2);color:#fff;font-size:18px;cursor:pointer;">🔄</button>
                </div>
            </div>
        </div>
        <script>
        (function() {{
            const parentWin = window.parent;
            const doc = parentWin.document;
            const video = document.getElementById("waCamVideo");
            const snapCanvas = document.getElementById("waSnapCanvas");
            const errMsg = document.getElementById("waCamErrMsg");
            const zoomBtns = Array.from(document.querySelectorAll(".wa-zoom-btn"));
            const shutterBtn = document.getElementById("waShutterBtn");
            const flipBtn = document.getElementById("waFlipCamBtn");
            const closeBtn = document.getElementById("waCamCloseBtn");
            const galBtn = document.getElementById("waOpenGalFromCam");

            let curStream = null;
            let facing = "environment";
            let curZoom = 1.0;

            function applyZoom(z) {{
                curZoom = z;
                video.style.transform = `scale(${{z}})`;
                zoomBtns.forEach(b => {{
                    const active = parseFloat(b.getAttribute("data-z")) === z;
                    b.style.background = active ? "#ffd54f" : "rgba(255,255,255,0.18)";
                    b.style.color = active ? "#000" : "#fff";
                }});
            }}

            zoomBtns.forEach(b => {{
                b.addEventListener("click", () => applyZoom(parseFloat(b.getAttribute("data-z"))));
            }});

            async function startCamStream() {{
                if (curStream) {{
                    curStream.getTracks().forEach(t => t.stop());
                }}
                try {{
                    curStream = await navigator.mediaDevices.getUserMedia({{
                        video: {{ facingMode: facing }},
                        audio: false
                    }});
                    video.srcObject = curStream;
                    errMsg.textContent = "";
                }} catch (e) {{
                    errMsg.textContent = "Camera open nahi ho saka: " + e.message;
                }}
            }}

            flipBtn.addEventListener("click", () => {{
                facing = (facing === "environment") ? "user" : "environment";
                startCamStream();
            }});

            function clickStreamlitToolbarBtn(labelText) {{
                const btns = Array.from(doc.querySelectorAll("button"));
                const target = btns.find(b => (b.innerText || "").includes(labelText));
                if (target) target.click();
            }}

            shutterBtn.addEventListener("click", () => {{
                if (!video.videoWidth || !video.videoHeight) return;
                const vw = video.videoWidth;
                const vh = video.videoHeight;
                const outW = Math.min(800, vw);
                const outH = Math.round((vh / vw) * outW);
                snapCanvas.width = outW;
                snapCanvas.height = outH;
                const sctx = snapCanvas.getContext("2d");
                const cropW = vw / curZoom;
                const cropH = vh / curZoom;
                const sx = Math.max(0, (vw - cropW) / 2);
                const sy = Math.max(0, (vh - cropH) / 2);
                sctx.drawImage(video, sx, sy, cropW, cropH, 0, 0, outW, outH);
                const dataUrl = snapCanvas.toDataURL("image/jpeg", 0.82);

                try {{
                    parentWin.__ganpatiLastCamDataUrl = dataUrl;
                    parentWin.__ganpatiLastCamSlot = {cur_slot};
                }} catch (e) {{}}

                if (curStream) curStream.getTracks().forEach(t => t.stop());
                clickStreamlitToolbarBtn("Cam");
            }});

            closeBtn.addEventListener("click", () => {{
                if (curStream) curStream.getTracks().forEach(t => t.stop());
                clickStreamlitToolbarBtn("Cam");
            }});

            galBtn.addEventListener("click", () => {{
                if (curStream) curStream.getTracks().forEach(t => t.stop());
                clickStreamlitToolbarBtn("Pic");
            }});

            startCamStream();
        }})();
        </script>
        """
        components.html(wa_full_cam_html, height=660)

    # Sync captured photo from parentWin into stage without page reload
    sync_cam_html = f"""
    <script>
    (function() {{
        const parentWin = window.parent;
        const dUrl = parentWin.__ganpatiLastCamDataUrl;
        const cSlot = parentWin.__ganpatiLastCamSlot || {cur_slot};
        if (!dUrl) return;
        parentWin.__ganpatiLastCamDataUrl = null;

        const b64Part = dUrl.split(",")[1] || "";
        if (!b64Part) return;

        const targetCanvas = parentWin.document.querySelector("canvas[id^='waCompleteCanvas_']");
        if (targetCanvas) {{
            const tCtx = targetCanvas.getContext("2d");
            const im = new Image();
            im.onload = function() {{
                targetCanvas.width = im.naturalWidth;
                targetCanvas.height = im.naturalHeight;
                tCtx.clearRect(0, 0, targetCanvas.width, targetCanvas.height);
                tCtx.drawImage(im, 0, 0, targetCanvas.width, targetCanvas.height);
            }};
            im.src = "data:image/jpeg;base64," + b64Part;
        }}
    }})();
    </script>
    """
    components.html(sync_cam_html, height=0)

    if st.session_state.wa_gallery_active:
        gal_files = st.file_uploader(
            "Select 1 to 6 Photos for FreeStyle Collage or Slots",
            type=["jpg", "jpeg", "png"],
            accept_multiple_files=True,
            key=f"wa_inline_gal_{cur_slot}"
        )
        if gal_files:
            if is_fs_mode:
                st.session_state.freestyle_photos = (st.session_state.freestyle_photos + [gf.getvalue() for gf in gal_files])[:6]
            target_idx = cur_slot
            for gf in gal_files:
                while target_idx <= MAX_PICS and target_idx != cur_slot and st.session_state.pic_bytes_store.get(target_idx) is not None:
                    target_idx += 1
                if target_idx <= MAX_PICS:
                    st.session_state.pic_bytes_store[target_idx] = gf.getvalue()
                    target_idx += 1
            st.session_state.wa_gallery_active = False
            st.session_state.wa_draw_tool = "text"
            st.rerun()

    if is_fs_mode:
        fs_c1, fs_c2, fs_c3 = st.columns([2.2, 1.0, 1.2])
        fs_add_files = fs_c1.file_uploader(
            "FreeStyle Collage mein 4-5 Photos add karein:",
            type=["jpg", "jpeg", "png"],
            accept_multiple_files=True,
            key="wa_fs_multi_up"
        )
        if fs_add_files:
            st.session_state.freestyle_photos = (st.session_state.freestyle_photos + [f.getvalue() for f in fs_add_files])[:6]
            st.rerun()

        if fs_c2.button("Load Slot Pics", key="wa_fs_load_slots", use_container_width=True):
            st.session_state.freestyle_photos = [v for v in st.session_state.pic_bytes_store.values() if v is not None][:6]
            st.rerun()

        if fs_c3.button("Clear FreeStyle", key="wa_fs_clear_btn", use_container_width=True):
            st.session_state.freestyle_photos = []
            st.rerun()

    fs_b64_list = []
    if is_fs_mode:
        for p_b in st.session_state.freestyle_photos[:6]:
            if p_b:
                fs_b64_list.append(encode_jpeg_b64(p_b, max_w=640))
        has_stage_content = len(fs_b64_list) > 0
        single_b64 = ""
    else:
        cur_raw_bytes = st.session_state.pic_bytes_store.get(cur_slot)
        has_stage_content = cur_raw_bytes is not None
        single_b64 = encode_jpeg_b64(cur_raw_bytes, max_w=900) if has_stage_content else ""

    if has_stage_content and not st.session_state.wa_cam_active:
        st_c1, st_c2, st_c3, st_c4, st_c5, st_c6, st_c7 = st.columns([0.55, 1.0, 0.55, 1.05, 0.85, 1.0, 0.95])
        st.session_state.wa_box_color = st_c1.color_picker(
            "BG Color",
            value=st.session_state.wa_box_color,
            label_visibility="collapsed",
            key="wa_direct_box_col"
        )
        bg_mode_choice = st_c2.selectbox(
            "BG Style",
            ["solid", "semi", "outline", "none"],
            index=["solid", "semi", "outline", "none"].index(st.session_state.wa_bg_mode),
            format_func=lambda m: {"solid": "BG: Solid", "semi": "BG: Semi", "outline": "BG: Border", "none": "BG: None"}[m],
            label_visibility="collapsed",
            key="wa_bg_mode_sel"
        )
        st.session_state.wa_bg_mode = bg_mode_choice

        st.session_state.wa_live_color = st_c3.color_picker(
            "Text Color",
            value=st.session_state.wa_live_color,
            label_visibility="collapsed",
            key="wa_direct_txt_col"
        )
        fmt_choice = st_c4.selectbox(
            "Text Format",
            ["bold", "italic", "bold_italic", "underline"],
            index=["bold", "italic", "bold_italic", "underline"].index(st.session_state.wa_text_format),
            format_func=lambda f: {"bold": "Fmt: Bold", "italic": "Fmt: Italic", "bold_italic": "Fmt: B+I", "underline": "Fmt: Underline"}[f],
            label_visibility="collapsed",
            key="wa_fmt_sel"
        )
        st.session_state.wa_text_format = fmt_choice

        font_choice = st_c5.selectbox(
            "Font",
            ["sans", "serif", "mono"],
            index=["sans", "serif", "mono"].index(st.session_state.wa_font_style),
            label_visibility="collapsed",
            key="wa_font_sel"
        )
        st.session_state.wa_font_style = font_choice

        case_choice = st_c6.selectbox(
            "Case",
            ["normal", "upper", "lower", "title"],
            index=["normal", "upper", "lower", "title"].index(st.session_state.wa_text_case),
            format_func=lambda c: {"normal": "Aa: Normal", "upper": "AA: CAPITAL", "lower": "aa: small", "title": "Aa: Title"}[c],
            label_visibility="collapsed",
            key="wa_case_sel"
        )
        st.session_state.wa_text_case = case_choice
        pen_clr_clicked = st_c7.button("Clear All", key="wa_clear_pen_btn", use_container_width=True)

        js_txt_color = json.dumps(st.session_state.wa_live_color or "#D32F2F")
        js_box_color = json.dumps(st.session_state.wa_box_color or "#FFE047")
        js_bg_mode = json.dumps(bg_mode_choice or "solid")
        js_font_style = json.dumps(font_choice or "sans")
        js_text_fmt = json.dumps(fmt_choice or "bold")
        js_text_case = json.dumps(case_choice or "upper")
        js_pen_color = json.dumps(st.session_state.wa_pen_color or "#FF2E2E")
        js_draw_tool = json.dumps(cur_tool)
        js_is_fs = "true" if is_fs_mode else "false"
        js_single_b64 = json.dumps(single_b64)
        js_fs_list = json.dumps(fs_b64_list)
        js_spawn_tick = int(st.session_state.wa_spawn_tick)

        js_clear_cmd = "true" if pen_clr_clicked else "false"
        js_undo_cmd = "true" if undo_clicked else "false"
        js_redo_cmd = "true" if redo_clicked else "false"

        cmd_bump = 1 if (pen_clr_clicked or undo_clicked or redo_clicked) else 0
        js_cmd_seq = int(st.session_state.wa_history_tick) + cmd_bump
        if cmd_bump:
            st.session_state.wa_history_tick = js_cmd_seq

        style_sync_key = f"{js_cmd_seq}_{bg_mode_choice}_{fmt_choice}_{font_choice}_{case_choice}_{st.session_state.wa_box_color}_{st.session_state.wa_live_color}"
        stage_key_id = f"fs_{len(fs_b64_list)}" if is_fs_mode else f"slot_{cur_slot}"

        complete_stage_html = f"""
        <div style="text-align:center;">
            <canvas id="waCompleteCanvas_{stage_key_id}" tabindex="0" style="width:100%;height:74dvh;min-height:480px;max-height:84dvh;border-radius:10px;border:1px solid #2a3942;touch-action:none;cursor:{"crosshair" if cur_tool in ("pen", "eraser") else "grab"};background:#f4f6f9;outline:none;"></canvas>
            <div style="margin-top:6px;font-size:12px;color:#aebac1;">
                <b>Cursor Active:</b> Text ke andar cursor (|) dikhega • Click karne par text hilenga nahi • Rotate/Align karte waqt 0° par alignment line dikhegi
            </div>
        </div>
        <script>
        (function() {{
            const canvas = document.getElementById("waCompleteCanvas_{stage_key_id}");
            if (!canvas) return;
            const ctx = canvas.getContext("2d");

            const isFreeStyle = {js_is_fs};
            const singleB64 = {js_single_b64};
            const fsB64List = {js_fs_list};

            const stateKey = "ganpati_wa_pc_v17_{order_no}_{sub_no}_{stage_key_id}";
            const histKey = "ganpati_wa_pc_hist_v17_{order_no}_{sub_no}_{stage_key_id}";
            const seqKey = "ganpati_wa_pc_seq_v17_{order_no}_{sub_no}_{stage_key_id}";
            const spawnKey = "ganpati_wa_pc_spawn_v17_{order_no}_{sub_no}_{stage_key_id}";
            const styleKey = "ganpati_wa_pc_style_v17_{order_no}_{sub_no}_{stage_key_id}";

            function defaultPhotos() {{
                const presets = [
                    {{ x: 28.0, y: 30.0, wScale: 0.72, hScale: 0.72, angle: 0 }},
                    {{ x: 72.0, y: 30.0, wScale: 0.72, hScale: 0.72, angle: 0 }},
                    {{ x: 28.0, y: 72.0, wScale: 0.72, hScale: 0.72, angle: 0 }},
                    {{ x: 72.0, y: 72.0, wScale: 0.72, hScale: 0.72, angle: 0 }},
                    {{ x: 50.0, y: 50.0, wScale: 0.76, hScale: 0.76, angle: 0 }},
                    {{ x: 50.0, y: 24.0, wScale: 0.68, hScale: 0.68, angle: 0 }},
                ];
                const arr = [];
                for (let i = 0; i < fsB64List.length; i++) {{
                    const pr = presets[i % presets.length];
                    arr.push({{
                        id: i,
                        x: pr.x,
                        y: pr.y,
                        wScale: pr.wScale,
                        hScale: pr.hScale,
                        angle: pr.angle
                    }});
                }}
                return arr;
            }}

            function loadSnapshot() {{
                try {{
                    const raw = sessionStorage.getItem(stateKey);
                    if (raw) {{
                        const p = JSON.parse(raw);
                        if (p && Array.isArray(p.texts) && Array.isArray(p.strokes)) {{
                            let pList = Array.isArray(p.photos) ? p.photos : defaultPhotos();
                            if (isFreeStyle && pList.length !== fsB64List.length) {{
                                pList = defaultPhotos();
                            }}
                            pList = pList.map(item => ({{
                                id: item.id,
                                x: item.x ?? 50.0,
                                y: item.y ?? 50.0,
                                wScale: item.wScale ?? item.scale ?? 0.75,
                                hScale: item.hScale ?? item.scale ?? 0.75,
                                angle: item.angle ?? 0.0
                            }}));
                            return {{ texts: p.texts, strokes: p.strokes, photos: pList }};
                        }}
                    }}
                }} catch (e) {{}}
                return {{ texts: [], strokes: [], photos: defaultPhotos() }};
            }}

            function loadHistory() {{
                try {{
                    const rawH = sessionStorage.getItem(histKey);
                    if (rawH) {{
                        const pH = JSON.parse(rawH);
                        if (pH && Array.isArray(pH.stack) && typeof pH.idx === "number") {{
                            return pH;
                        }}
                    }}
                }} catch (e) {{}}
                const initS = loadSnapshot();
                return {{ stack: [JSON.stringify(initS)], idx: 0 }};
            }}

            let snap = loadSnapshot();
            let textItems = snap.texts;
            let strokes = snap.strokes;
            let photoCards = snap.photos;
            let hist = loadHistory();

            let activeColor = {js_txt_color};
            let activeBoxColor = {js_box_color};
            let bgMode = {js_bg_mode};
            let fontStyle = {js_font_style};
            let textFormat = {js_text_fmt};
            let textCase = {js_text_case};
            const penColor = {js_pen_color};
            const drawTool = {js_draw_tool};
            const spawnTick = {js_spawn_tick};
            const styleSig = {json.dumps(style_sync_key)};

            const cmdSeq = {js_cmd_seq};
            const doClear = {js_clear_cmd};
            const doUndo = {js_undo_cmd};
            const doRedo = {js_redo_cmd};

            function applyCaseTransform(strVal, cMode) {{
                const s = String(strVal ?? "");
                if (cMode === "upper") return s.toUpperCase();
                if (cMode === "lower") return s.toLowerCase();
                if (cMode === "title") {{
                    return s.replace(/\\b\\w+/g, w => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase());
                }}
                return s;
            }}

            function buildCanvasFontStr(fSize, fStyle, fFmt) {{
                const fam = (fStyle === "serif")
                    ? "Georgia, 'Times New Roman', serif"
                    : ((fStyle === "mono") ? "'Courier New', monospace" : "Arial, Helvetica, sans-serif");
                const isItalic = (fFmt === "italic" || fFmt === "bold_italic");
                const isBold = (fFmt === "bold" || fFmt === "bold_italic" || fFmt === "underline");
                return `${{isItalic ? "italic " : ""}}${{isBold ? "bold " : ""}}${{fSize}}px ${{fam}}`;
            }}

            let selectedTextIdx = textItems.length > 0 ? textItems.length - 1 : -1;
            let selectedPhotoIdx = photoCards.length > 0 ? photoCards.length - 1 : -1;
            let showAlignGuideNow = false;
            let cursorVisible = true;
            let dragOp = null;
            let dragMovedEnough = false;
            let currentStroke = null;
            let pointerStart = null;
            let pinchStartDist = 0;
            let pinchStartW = 0.75;
            let pinchStartH = 0.75;
            let pinchStartScale = 1.0;
            let pinchStartAngle = 0.0;
            let pinchStartRad = 0.0;

            let singleImg = null;
            let fsImgs = [];
            let loadedCount = 0;
            const totalToLoad = isFreeStyle ? fsB64List.length : 1;

            function writeCurrentState() {{
                try {{
                    sessionStorage.setItem(stateKey, JSON.stringify({{ texts: textItems, strokes: strokes, photos: photoCards }}));
                    sessionStorage.setItem(histKey, JSON.stringify(hist));
                }} catch (e) {{}}
            }}

            function pushUndoSnapshot() {{
                const serialized = JSON.stringify({{ texts: textItems, strokes: strokes, photos: photoCards }});
                if (hist.stack[hist.idx] === serialized) {{
                    writeCurrentState();
                    return;
                }}
                hist.stack = hist.stack.slice(0, hist.idx + 1);
                hist.stack.push(serialized);
                if (hist.stack.length > 60) hist.stack.shift();
                hist.idx = hist.stack.length - 1;
                writeCurrentState();
            }}

            function applySnapString(sStr) {{
                const obj = JSON.parse(sStr);
                textItems = Array.isArray(obj.texts) ? obj.texts : [];
                strokes = Array.isArray(obj.strokes) ? obj.strokes : [];
                if (Array.isArray(obj.photos)) photoCards = obj.photos;
                selectedTextIdx = textItems.length > 0 ? textItems.length - 1 : -1;
                showAlignGuideNow = false;
                writeCurrentState();
                renderScene();
            }}

            function spawnNewTextSticker() {{
                const yOff = Math.min(82.0, 35.0 + textItems.length * 10.0);
                textItems.push({{
                    text: "",
                    x: 50.0,
                    y: yOff,
                    wPct: 36.0,
                    scale: 1.0,
                    angle: 0.0,
                    color: activeColor || "#D32F2F",
                    boxColor: activeBoxColor || "#FFE047",
                    bgMode: bgMode || "solid",
                    fontStyle: fontStyle || "sans",
                    textFormat: textFormat || "bold",
                    textCase: textCase || "upper"
                }});
                selectedTextIdx = textItems.length - 1;
                showAlignGuideNow = false;
                cursorVisible = true;
                pushUndoSnapshot();
                renderScene();
                try {{ canvas.focus(); }} catch (e) {{}}
            }}

            let lastSpawn = -1;
            try {{ lastSpawn = parseInt(sessionStorage.getItem(spawnKey) || "-1", 10); }} catch (e) {{}}
            if (spawnTick > 0 && spawnTick !== lastSpawn) {{
                try {{ sessionStorage.setItem(spawnKey, String(spawnTick)); }} catch (e) {{}}
                spawnNewTextSticker();
            }}

            let lastStyleSig = "";
            try {{ lastStyleSig = sessionStorage.getItem(styleKey) || ""; }} catch (e) {{}}
            if (styleSig !== lastStyleSig) {{
                try {{ sessionStorage.setItem(styleKey, styleSig); }} catch (e) {{}}
                const targetIdx = (selectedTextIdx >= 0 && textItems[selectedTextIdx])
                    ? selectedTextIdx
                    : (textItems.length > 0 ? textItems.length - 1 : -1);
                if (targetIdx >= 0 && textItems[targetIdx]) {{
                    selectedTextIdx = targetIdx;
                    const tgt = textItems[targetIdx];
                    tgt.color = activeColor;
                    tgt.boxColor = activeBoxColor;
                    tgt.bgMode = bgMode;
                    tgt.fontStyle = fontStyle;
                    tgt.textFormat = textFormat;
                    tgt.textCase = textCase;
                    tgt.text = applyCaseTransform(tgt.text || "", textCase);
                    pushUndoSnapshot();
                }}
            }}

            function wrapLinesToWidth(ctx2d, text, maxWidthPx, fSize, fStyle, fFmt) {{
                const paragraphs = String(text ?? "").split("\\n");
                const lines = [];
                ctx2d.font = buildCanvasFontStr(fSize, fStyle, fFmt);
                for (const para of paragraphs) {{
                    const words = para.split(/\\s+/).filter(Boolean);
                    if (words.length === 0) {{
                        lines.push("");
                        continue;
                    }}
                    let curLine = words[0];
                    for (let i = 1; i < words.length; i++) {{
                        const testLine = curLine + " " + words[i];
                        if (ctx2d.measureText(testLine).width <= maxWidthPx) {{
                            curLine = testLine;
                        }} else {{
                            lines.push(curLine);
                            curLine = words[i];
                        }}
                    }}
                    while (ctx2d.measureText(curLine).width > maxWidthPx && curLine.length > 1) {{
                        let cut = curLine.length - 1;
                        while (cut > 1 && ctx2d.measureText(curLine.slice(0, cut)).width > maxWidthPx) {{
                            cut -= 1;
                        }}
                        lines.push(curLine.slice(0, cut));
                        curLine = curLine.slice(cut);
                    }}
                    lines.push(curLine);
                }}
                return lines.length > 0 ? lines : [""];
            }}

            function computeStickerLayout(it) {{
                const baseFont = Math.max(18, Math.round(Math.min(canvas.width, canvas.height) * 0.045));
                const fontSize = Math.max(12, Math.round(baseFont * (it.scale || 1.0)));
                const fStyle = it.fontStyle || fontStyle;
                const fFmt = it.textFormat || textFormat;
                ctx.save();
                ctx.font = buildCanvasFontStr(fontSize, fStyle, fFmt);

                const minBoxW = Math.max(110, fontSize * 3.6);
                const maxBoxW = canvas.width * 0.86;
                const desiredW = Math.max(minBoxW, Math.min(maxBoxW, ((it.wPct || 36.0) / 100.0) * canvas.width));

                const rawLines = wrapLinesToWidth(ctx, it.text, Math.max(40, desiredW - fontSize * 1.4), fontSize, fStyle, fFmt);
                let widestLine = 0;
                for (const ln of rawLines) {{
                    widestLine = Math.max(widestLine, ctx.measureText(ln).width);
                }}
                const boxW = Math.max(minBoxW, Math.min(maxBoxW, Math.max(desiredW * 0.55, widestLine + fontSize * 1.6)));
                const lineH = Math.round(fontSize * 1.25);
                const padV = Math.max(8, Math.round(fontSize * 0.35));
                const boxH = Math.max(Math.round(fontSize * 1.65), rawLines.length * lineH + padV * 2);
                ctx.restore();

                const cx = ((it.x || 50.0) / 100.0) * canvas.width;
                const cy = ((it.y || 75.0) / 100.0) * canvas.height;
                const angleRad = ((it.angle || 0.0) * Math.PI) / 180.0;

                const lx = cx + (-boxW / 2 + 8) * Math.cos(angleRad);
                const ly = cy + (-boxW / 2 + 8) * Math.sin(angleRad);

                const rxLocal = boxW / 2 - 10;
                const ryLocal = -boxH / 2 + 10;
                const rx = cx + rxLocal * Math.cos(angleRad) - ryLocal * Math.sin(angleRad);
                const ry = cy + rxLocal * Math.sin(angleRad) + ryLocal * Math.cos(angleRad);

                const dxLocal = -boxW / 2 + 10;
                const dyLocal = -boxH / 2 + 10;
                const delX = cx + dxLocal * Math.cos(angleRad) - dyLocal * Math.sin(angleRad);
                const delY = cy + dxLocal * Math.sin(angleRad) + dyLocal * Math.cos(angleRad);

                return {{
                    cx, cy, boxW, boxH, fontSize, lineH, rawLines, angleRad, fStyle, fFmt,
                    leftHandle: {{ x: lx, y: ly }},
                    rightHandle: {{ x: rx, y: ry }},
                    delHandle: {{ x: delX, y: delY }}
                }};
            }}

            function rotPt(cx, cy, lx, ly, angleRad) {{
                return {{
                    x: cx + lx * Math.cos(angleRad) - ly * Math.sin(angleRad),
                    y: cy + lx * Math.sin(angleRad) + ly * Math.cos(angleRad)
                }};
            }}

            function computePhotoCardLayout(pc, imgObj) {{
                const baseDim = Math.min(canvas.width, canvas.height) * 0.42;
                const aspect = (imgObj && imgObj.naturalWidth && imgObj.naturalHeight)
                    ? (imgObj.naturalWidth / imgObj.naturalHeight)
                    : 1.0;
                const ws = pc.wScale ?? pc.scale ?? 0.75;
                const hs = pc.hScale ?? pc.scale ?? 0.75;
                let w = Math.max(70, Math.min(canvas.width * 0.88, baseDim * ws));
                let h = Math.max(70, Math.min(canvas.height * 0.88, (baseDim / Math.max(0.35, Math.min(2.8, aspect))) * hs));

                const cx = ((pc.x || 50.0) / 100.0) * canvas.width;
                const cy = ((pc.y || 50.0) / 100.0) * canvas.height;
                const angleRad = ((pc.angle || 0.0) * Math.PI) / 180.0;

                return {{
                    cx, cy, w, h, angleRad,
                    rightCorner: rotPt(cx, cy, w / 2 - 8, -h / 2 + 8, angleRad),
                    delCorner: rotPt(cx, cy, -w / 2 + 8, -h / 2 + 8, angleRad),
                    leftEdge: rotPt(cx, cy, -w / 2, 0, angleRad),
                    rightEdge: rotPt(cx, cy, w / 2, 0, angleRad),
                    topEdge: rotPt(cx, cy, 0, -h / 2, angleRad),
                    bottomEdge: rotPt(cx, cy, 0, h / 2, angleRad)
                }};
            }}

            function drawSticker(it, showHandles) {{
                const lay = computeStickerLayout(it);
                const mBg = it.bgMode || bgMode || "solid";
                const bCol = it.boxColor || "#FFE047";
                const tCol = it.color || "#D32F2F";

                if (showHandles && drawTool === "text" && showAlignGuideNow && Math.abs(it.angle || 0) === 0) {{
                    ctx.save();
                    ctx.strokeStyle = "#00e5ff";
                    ctx.lineWidth = 2;
                    ctx.setLineDash([7, 5]);
                    ctx.beginPath();
                    ctx.moveTo(0, lay.cy);
                    ctx.lineTo(canvas.width, lay.cy);
                    ctx.stroke();
                    ctx.restore();
                }}

                ctx.save();
                ctx.translate(lay.cx, lay.cy);
                ctx.rotate(lay.angleRad);

                if (mBg === "solid") {{
                    ctx.fillStyle = bCol;
                    ctx.beginPath();
                    if (ctx.roundRect) ctx.roundRect(-lay.boxW / 2, -lay.boxH / 2, lay.boxW, lay.boxH, 8);
                    else ctx.rect(-lay.boxW / 2, -lay.boxH / 2, lay.boxW, lay.boxH);
                    ctx.fill();
                }} else if (mBg === "semi") {{
                    ctx.save();
                    ctx.globalAlpha = 0.65;
                    ctx.fillStyle = bCol;
                    ctx.beginPath();
                    if (ctx.roundRect) ctx.roundRect(-lay.boxW / 2, -lay.boxH / 2, lay.boxW, lay.boxH, 8);
                    else ctx.rect(-lay.boxW / 2, -lay.boxH / 2, lay.boxW, lay.boxH);
                    ctx.fill();
                    ctx.restore();
                }} else if (mBg === "outline") {{
                    ctx.strokeStyle = bCol;
                    ctx.lineWidth = 3;
                    ctx.beginPath();
                    if (ctx.roundRect) ctx.roundRect(-lay.boxW / 2, -lay.boxH / 2, lay.boxW, lay.boxH, 8);
                    else ctx.rect(-lay.boxW / 2, -lay.boxH / 2, lay.boxW, lay.boxH);
                    ctx.stroke();
                }}

                if (showHandles) {{
                    ctx.strokeStyle = "#00a884";
                    ctx.lineWidth = 2.5;
                    ctx.beginPath();
                    if (ctx.roundRect) ctx.roundRect(-lay.boxW / 2, -lay.boxH / 2, lay.boxW, lay.boxH, 8);
                    else ctx.rect(-lay.boxW / 2, -lay.boxH / 2, lay.boxW, lay.boxH);
                    ctx.stroke();
                }}

                ctx.font = buildCanvasFontStr(lay.fontSize, lay.fStyle, lay.fFmt);
                ctx.textAlign = "center";
                ctx.textBaseline = "middle";
                ctx.fillStyle = tCol;

                const totalTextH = lay.rawLines.length * lay.lineH;
                const startY = -totalTextH / 2 + lay.lineH / 2;
                for (let i = 0; i < lay.rawLines.length; i++) {{
                    const lnText = lay.rawLines[i];
                    const isLastLine = (i === lay.rawLines.length - 1);
                    const curY = startY + i * lay.lineH;
                    ctx.fillText(lnText, 0, curY);

                    if (lay.fFmt === "underline" && lnText.length > 0) {{
                        const lnW = ctx.measureText(lnText).width;
                        ctx.save();
                        ctx.strokeStyle = tCol;
                        ctx.lineWidth = Math.max(2, Math.round(lay.fontSize * 0.08));
                        ctx.beginPath();
                        ctx.moveTo(-lnW / 2, curY + lay.fontSize * 0.45);
                        ctx.lineTo(lnW / 2, curY + lay.fontSize * 0.45);
                        ctx.stroke();
                        ctx.restore();
                    }}

                    if (showHandles && drawTool === "text" && isLastLine && cursorVisible) {{
                        const lnW = ctx.measureText(lnText).width;
                        const curX = Math.min(lay.boxW / 2 - 18, lnW / 2 + 4);
                        ctx.save();
                        ctx.strokeStyle = tCol;
                        ctx.lineWidth = Math.max(2, Math.round(lay.fontSize * 0.08));
                        ctx.beginPath();
                        ctx.moveTo(curX, curY - lay.fontSize * 0.52);
                        ctx.lineTo(curX, curY + lay.fontSize * 0.52);
                        ctx.stroke();
                        ctx.restore();
                    }}
                }}

                if (showHandles) {{
                    const pillW = Math.max(6, Math.round(lay.boxH * 0.14));
                    const pillH = Math.max(18, Math.round(lay.boxH * 0.54));
                    ctx.fillStyle = "#18c4d8";
                    ctx.beginPath();
                    if (ctx.roundRect) ctx.roundRect(-lay.boxW / 2 + 4, -pillH / 2, pillW, pillH, pillW / 2);
                    else ctx.rect(-lay.boxW / 2 + 4, -pillH / 2, pillW, pillH);
                    ctx.fill();

                    const dRad = Math.max(11, Math.round(Math.min(canvas.width, canvas.height) * 0.021));
                    const dx = -lay.boxW / 2 + 10;
                    const dy = -lay.boxH / 2 + 10;
                    ctx.fillStyle = "rgba(211, 47, 47, 0.92)";
                    ctx.beginPath();
                    ctx.arc(dx, dy, dRad, 0, Math.PI * 2);
                    ctx.fill();
                    ctx.strokeStyle = "#ffffff";
                    ctx.lineWidth = 2;
                    ctx.beginPath();
                    ctx.moveTo(dx - dRad * 0.4, dy - dRad * 0.4);
                    ctx.lineTo(dx + dRad * 0.4, dy + dRad * 0.4);
                    ctx.moveTo(dx + dRad * 0.4, dy - dRad * 0.4);
                    ctx.lineTo(dx - dRad * 0.4, dy + dRad * 0.4);
                    ctx.stroke();

                    const hRad = Math.max(12, Math.round(Math.min(canvas.width, canvas.height) * 0.024));
                    const hx = lay.boxW / 2 - 10;
                    const hy = -lay.boxH / 2 + 10;
                    ctx.fillStyle = "rgba(80, 86, 92, 0.88)";
                    ctx.beginPath();
                    ctx.arc(hx, hy, hRad, 0, Math.PI * 2);
                    ctx.fill();
                    ctx.strokeStyle = "#ffffff";
                    ctx.lineWidth = 2;
                    ctx.beginPath();
                    ctx.moveTo(hx - hRad * 0.42, hy + hRad * 0.42);
                    ctx.lineTo(hx + hRad * 0.42, hy - hRad * 0.42);
                    ctx.stroke();
                }}

                ctx.restore();
                return lay;
            }}

            function drawEdgePill(x, y, horiz) {{
                const pLong = 24;
                const pShort = 8;
                ctx.fillStyle = "#18c4d8";
                ctx.strokeStyle = "#0b2545";
                ctx.lineWidth = 1.5;
                ctx.beginPath();
                if (horiz) {{
                    if (ctx.roundRect) ctx.roundRect(x - pLong / 2, y - pShort / 2, pLong, pShort, 4);
                    else ctx.rect(x - pLong / 2, y - pShort / 2, pLong, pShort);
                }} else {{
                    if (ctx.roundRect) ctx.roundRect(x - pShort / 2, y - pLong / 2, pShort, pLong, 4);
                    else ctx.rect(x - pShort / 2, y - pLong / 2, pShort, pLong);
                }}
                ctx.fill();
                ctx.stroke();
            }}

            function renderScene() {{
                if (loadedCount < totalToLoad) return;
                if (isFreeStyle) {{
                    canvas.width = 900;
                    canvas.height = 900;
                    ctx.fillStyle = "#f4f6f9";
                    ctx.fillRect(0, 0, canvas.width, canvas.height);

                    for (let i = 0; i < photoCards.length; i++) {{
                        const pc = photoCards[i];
                        const imObj = fsImgs[pc.id];
                        if (!imObj) continue;
                        const lay = computePhotoCardLayout(pc, imObj);
                        ctx.save();
                        ctx.translate(lay.cx, lay.cy);
                        ctx.rotate(lay.angleRad);

                        ctx.fillStyle = "#ffffff";
                        ctx.fillRect(-lay.w / 2 - 6, -lay.h / 2 - 6, lay.w + 12, lay.h + 12);
                        ctx.drawImage(imObj, -lay.w / 2, -lay.h / 2, lay.w, lay.h);

                        if (drawTool === "text" && i === selectedPhotoIdx && selectedTextIdx < 0) {{
                            ctx.strokeStyle = "#00a884";
                            ctx.lineWidth = 3;
                            ctx.strokeRect(-lay.w / 2 - 6, -lay.h / 2 - 6, lay.w + 12, lay.h + 12);

                            drawEdgePill(0, -lay.h / 2 - 6, true);
                            drawEdgePill(0, lay.h / 2 + 6, true);
                            drawEdgePill(-lay.w / 2 - 6, 0, false);
                            drawEdgePill(lay.w / 2 + 6, 0, false);

                            const hRad = 14;
                            const hx = lay.w / 2 - 8;
                            const hy = -lay.h / 2 + 8;
                            ctx.fillStyle = "rgba(31, 78, 120, 0.92)";
                            ctx.beginPath();
                            ctx.arc(hx, hy, hRad, 0, Math.PI * 2);
                            ctx.fill();
                            ctx.strokeStyle = "#fff";
                            ctx.lineWidth = 2;
                            ctx.beginPath();
                            ctx.moveTo(hx - 5, hy + 5);
                            ctx.lineTo(hx + 5, hy - 5);
                            ctx.stroke();

                            const dx = -lay.w / 2 + 8;
                            const dy = -lay.h / 2 + 8;
                            ctx.fillStyle = "rgba(211, 47, 47, 0.92)";
                            ctx.beginPath();
                            ctx.arc(dx, dy, 12, 0, Math.PI * 2);
                            ctx.fill();
                            ctx.strokeStyle = "#fff";
                            ctx.beginPath();
                            ctx.moveTo(dx - 4, dy - 4);
                            ctx.lineTo(dx + 4, dy + 4);
                            ctx.moveTo(dx + 4, dy - 4);
                            ctx.lineTo(dx - 4, dy + 4);
                            ctx.stroke();
                        }}
                        ctx.restore();
                    }}
                }} else {{
                    if (!singleImg || !singleImg.complete || singleImg.naturalWidth === 0) return;
                    canvas.width = singleImg.naturalWidth;
                    canvas.height = singleImg.naturalHeight;
                    ctx.clearRect(0, 0, canvas.width, canvas.height);
                    ctx.drawImage(singleImg, 0, 0, canvas.width, canvas.height);
                }}

                ctx.lineCap = "round";
                ctx.lineJoin = "round";
                for (const stLine of strokes) {{
                    if (!stLine.pts || stLine.pts.length < 2) continue;
                    ctx.strokeStyle = stLine.color || "#FF2E2E";
                    ctx.lineWidth = Math.max(4, Math.round(Math.min(canvas.width, canvas.height) * 0.009));
                    ctx.beginPath();
                    ctx.moveTo(stLine.pts[0].x * canvas.width, stLine.pts[0].y * canvas.height);
                    for (let i = 1; i < stLine.pts.length; i++) {{
                        ctx.lineTo(stLine.pts[i].x * canvas.width, stLine.pts[i].y * canvas.height);
                    }}
                    ctx.stroke();
                }}

                for (let i = 0; i < textItems.length; i++) {{
                    drawSticker(textItems[i], drawTool === "text" && i === selectedTextIdx);
                }}
            }}

            if (isFreeStyle) {{
                fsImgs = fsB64List.map(b64 => {{
                    const im = new Image();
                    im.onload = () => {{
                        loadedCount += 1;
                        if (loadedCount >= totalToLoad) renderScene();
                    }};
                    im.src = "data:image/jpeg;base64," + b64;
                    return im;
                }});
            }} else {{
                singleImg = new Image();
                singleImg.onload = () => {{
                    loadedCount = 1;
                    renderScene();
                }};
                singleImg.src = "data:image/jpeg;base64," + singleB64;
            }}

            setInterval(() => {{
                if (drawTool === "text" && selectedTextIdx >= 0 && textItems[selectedTextIdx]) {{
                    cursorVisible = !cursorVisible;
                    renderScene();
                }}
            }}, 550);

            let lastSeq = -1;
            try {{ lastSeq = parseInt(sessionStorage.getItem(seqKey) || "-1", 10); }} catch (e) {{}}
            if (cmdSeq !== lastSeq) {{
                try {{ sessionStorage.setItem(seqKey, String(cmdSeq)); }} catch (e) {{}}
                if (doClear) {{
                    textItems = [];
                    strokes = [];
                    selectedTextIdx = -1;
                    showAlignGuideNow = false;
                    pushUndoSnapshot();
                }} else if (doUndo && hist.idx > 0) {{
                    hist.idx -= 1;
                    applySnapString(hist.stack[hist.idx]);
                }} else if (doRedo && hist.idx < hist.stack.length - 1) {{
                    hist.idx += 1;
                    applySnapString(hist.stack[hist.idx]);
                }}
            }}

            canvas.addEventListener("keydown", function(e) {{
                if (drawTool !== "text") return;
                if (selectedTextIdx < 0 || !textItems[selectedTextIdx]) return;
                const tgt = textItems[selectedTextIdx];

                if (e.key === "Backspace" || e.key === "Delete") {{
                    e.preventDefault();
                    e.stopPropagation();
                    const curStr = String(tgt.text || "");
                    if (curStr.length > 0) {{
                        tgt.text = curStr.slice(0, -1);
                        cursorVisible = true;
                        pushUndoSnapshot();
                        renderScene();
                    }}
                    return;
                }}

                if (e.key === "Enter") {{
                    e.preventDefault();
                    e.stopPropagation();
                    tgt.text = String(tgt.text || "") + "\\n";
                    cursorVisible = true;
                    pushUndoSnapshot();
                    renderScene();
                    return;
                }}

                if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {{
                    e.preventDefault();
                    e.stopPropagation();
                    const nextRaw = String(tgt.text || "") + e.key;
                    tgt.text = applyCaseTransform(nextRaw, tgt.textCase || textCase);
                    tgt.color = activeColor;
                    tgt.boxColor = activeBoxColor;
                    tgt.bgMode = bgMode;
                    tgt.fontStyle = fontStyle;
                    tgt.textFormat = textFormat;
                    tgt.textCase = textCase;
                    cursorVisible = true;
                    pushUndoSnapshot();
                    renderScene();
                }}
            }});

            function toCanvasPt(clientX, clientY) {{
                const rect = canvas.getBoundingClientRect();
                const scaleX = canvas.width / Math.max(1, rect.width);
                const scaleY = canvas.height / Math.max(1, rect.height);
                return {{
                    x: (clientX - rect.left) * scaleX,
                    y: (clientY - rect.top) * scaleY,
                    nx: Math.max(0, Math.min(1, (clientX - rect.left) / Math.max(1, rect.width))),
                    ny: Math.max(0, Math.min(1, (clientY - rect.top) / Math.max(1, rect.height)))
                }};
            }}

            function eraseAtNorm(nx, ny) {{
                const rad = 0.045;
                const nextStrokes = [];
                for (const stLine of strokes) {{
                    if (!stLine.pts || stLine.pts.length === 0) continue;
                    let seg = [];
                    for (const pt of stLine.pts) {{
                        const d = Math.hypot(pt.x - nx, pt.y - ny);
                        if (d > rad) {{
                            seg.push(pt);
                        }} else {{
                            if (seg.length >= 2) nextStrokes.push({{ color: stLine.color, pts: seg }});
                            seg = [];
                        }}
                    }}
                    if (seg.length >= 2) nextStrokes.push({{ color: stLine.color, pts: seg }});
                }}
                strokes = nextStrokes;
            }}

            function hitTestSticker(it, pt) {{
                const lay = computeStickerLayout(it);
                const hHit = Math.max(22, canvas.width * 0.04);
                if (Math.hypot(pt.x - lay.delHandle.x, pt.y - lay.delHandle.y) <= hHit) return "del";
                if (Math.hypot(pt.x - lay.rightHandle.x, pt.y - lay.rightHandle.y) <= hHit) return "rot_scale";
                if (Math.hypot(pt.x - lay.leftHandle.x, pt.y - lay.leftHandle.y) <= hHit) return "left_wrap";
                const dx = pt.x - lay.cx;
                const dy = pt.y - lay.cy;
                const cosA = Math.cos(-lay.angleRad);
                const sinA = Math.sin(-lay.angleRad);
                const locX = dx * cosA - dy * sinA;
                const locY = dx * sinA + dy * cosA;
                if (Math.abs(locX) <= lay.boxW / 2 + 12 && Math.abs(locY) <= lay.boxH / 2 + 12) return "move";
                return null;
            }}

            function applyStickerGesture(it, part, pt) {{
                if (part === "move") {{
                    it.x = Math.max(8, Math.min(92, pt.nx * 100.0));
                    it.y = Math.max(8, Math.min(92, pt.ny * 100.0));
                }} else if (part === "left_wrap") {{
                    const lay = computeStickerLayout(it);
                    const dx = pt.x - lay.cx;
                    const dy = pt.y - lay.cy;
                    const cosA = Math.cos(-lay.angleRad);
                    const sinA = Math.sin(-lay.angleRad);
                    const locX = dx * cosA - dy * sinA;
                    const newW = Math.max(110, Math.min(canvas.width * 0.86, Math.abs(locX) * 2));
                    it.wPct = (newW / canvas.width) * 100.0;
                }} else if (part === "rot_scale") {{
                    const lay = computeStickerLayout(it);
                    const dx = pt.x - lay.cx;
                    const dy = pt.y - lay.cy;
                    const dist = Math.max(25, Math.hypot(dx, dy));
                    const baseDist = Math.max(40, Math.hypot(lay.boxW / 2, lay.boxH / 2));
                    it.scale = Math.max(0.5, Math.min(3.2, +((dist / baseDist)).toFixed(2)));
                    let deg = (Math.atan2(dy, dx) * 180.0) / Math.PI + 45.0;
                    while (deg > 180) deg -= 360;
                    while (deg < -180) deg += 360;
                    if (Math.abs(deg) <= 3.5) {{
                        it.angle = 0;
                        showAlignGuideNow = true;
                    }} else {{
                        it.angle = Math.round(deg);
                        showAlignGuideNow = false;
                    }}
                }}
            }}

            function hitTestPhotoCard(pc, pt) {{
                const imObj = fsImgs[pc.id];
                const lay = computePhotoCardLayout(pc, imObj);
                const hHit = 28;
                if (Math.hypot(pt.x - lay.delCorner.x, pt.y - lay.delCorner.y) <= hHit) return "del_photo";
                if (Math.hypot(pt.x - lay.rightCorner.x, pt.y - lay.rightCorner.y) <= hHit) return "rot_scale_photo";
                if (Math.hypot(pt.x - lay.leftEdge.x, pt.y - lay.leftEdge.y) <= hHit) return "stretch_x";
                if (Math.hypot(pt.x - lay.rightEdge.x, pt.y - lay.rightEdge.y) <= hHit) return "stretch_x";
                if (Math.hypot(pt.x - lay.topEdge.x, pt.y - lay.topEdge.y) <= hHit) return "stretch_y";
                if (Math.hypot(pt.x - lay.bottomEdge.x, pt.y - lay.bottomEdge.y) <= hHit) return "stretch_y";

                const dx = pt.x - lay.cx;
                const dy = pt.y - lay.cy;
                const cosA = Math.cos(-lay.angleRad);
                const sinA = Math.sin(-lay.angleRad);
                const locX = dx * cosA - dy * sinA;
                const locY = dx * sinA + dy * cosA;
                if (Math.abs(locX) <= lay.w / 2 + 8 && Math.abs(locY) <= lay.h / 2 + 8) return "move_photo";
                return null;
            }}

            function applyPhotoGesture(pc, part, pt, imObj) {{
                const baseDim = Math.min(canvas.width, canvas.height) * 0.42;
                const aspect = (imObj && imObj.naturalWidth && imObj.naturalHeight)
                    ? (imObj.naturalWidth / imObj.naturalHeight)
                    : 1.0;
                const baseHDim = baseDim / Math.max(0.35, Math.min(2.8, aspect));
                const cx = ((pc.x || 50.0) / 100.0) * canvas.width;
                const cy = ((pc.y || 50.0) / 100.0) * canvas.height;
                const angleRad = ((pc.angle || 0.0) * Math.PI) / 180.0;
                const dx = pt.x - cx;
                const dy = pt.y - cy;
                const cosA = Math.cos(-angleRad);
                const sinA = Math.sin(-angleRad);
                const locX = dx * cosA - dy * sinA;
                const locY = dx * sinA + dy * cosA;

                if (part === "move_photo") {{
                    pc.x = Math.max(8, Math.min(92, pt.nx * 100.0));
                    pc.y = Math.max(8, Math.min(92, pt.ny * 100.0));
                }} else if (part === "stretch_x") {{
                    const newW = Math.max(70, Math.min(canvas.width * 0.88, Math.abs(locX) * 2));
                    pc.wScale = Math.max(0.2, Math.min(2.2, +(newW / Math.max(1, baseDim)).toFixed(2)));
                }} else if (part === "stretch_y") {{
                    const newH = Math.max(70, Math.min(canvas.height * 0.88, Math.abs(locY) * 2));
                    pc.hScale = Math.max(0.2, Math.min(2.2, +(newH / Math.max(1, baseHDim)).toFixed(2)));
                }} else if (part === "rot_scale_photo") {{
                    const dist = Math.max(40, Math.hypot(dx, dy));
                    const curAvg = ((pc.wScale ?? 0.75) + (pc.hScale ?? 0.75)) / 2;
                    const lay = computePhotoCardLayout(pc, imObj);
                    const baseDist = Math.max(60, Math.hypot(lay.w / 2, lay.h / 2));
                    const ratio = Math.max(0.45, Math.min(1.8, dist / baseDist));
                    pc.wScale = Math.max(0.25, Math.min(2.2, +(curAvg * ratio).toFixed(2)));
                    pc.hScale = Math.max(0.25, Math.min(2.2, +(curAvg * ratio).toFixed(2)));
                    let deg = (Math.atan2(dy, dx) * 180.0) / Math.PI + 45.0;
                    while (deg > 180) deg -= 360;
                    while (deg < -180) deg += 360;
                    pc.angle = Math.abs(deg) <= 3.5 ? 0 : Math.round(deg);
                }}
            }}

            function handlePointerDown(clientX, clientY) {{
                try {{ canvas.focus(); }} catch (e) {{}}
                cursorVisible = true;
                pointerStart = {{ x: clientX, y: clientY }};
                dragMovedEnough = false;
                const pt = toCanvasPt(clientX, clientY);

                if (drawTool === "pen") {{
                    dragOp = "pen";
                    dragMovedEnough = true;
                    showAlignGuideNow = false;
                    currentStroke = {{ color: penColor, pts: [{{ x: pt.nx, y: pt.ny }}] }};
                    strokes.push(currentStroke);
                    renderScene();
                    return;
                }}
                if (drawTool === "eraser") {{
                    dragOp = "eraser";
                    dragMovedEnough = true;
                    showAlignGuideNow = false;
                    eraseAtNorm(pt.nx, pt.ny);
                    renderScene();
                    return;
                }}

                for (let i = textItems.length - 1; i >= 0; i--) {{
                    const part = hitTestSticker(textItems[i], pt);
                    if (part) {{
                        selectedTextIdx = i;
                        showAlignGuideNow = false;
                        if (part === "del") {{
                            textItems.splice(i, 1);
                            selectedTextIdx = textItems.length > 0 ? textItems.length - 1 : -1;
                            pushUndoSnapshot();
                            renderScene();
                            return;
                        }}
                        dragOp = part + "_txt:" + i;
                        renderScene();
                        return;
                    }}
                }}

                selectedTextIdx = -1;
                showAlignGuideNow = false;

                if (isFreeStyle) {{
                    for (let i = photoCards.length - 1; i >= 0; i--) {{
                        const pPart = hitTestPhotoCard(photoCards[i], pt);
                        if (pPart) {{
                            const movedCard = photoCards.splice(i, 1)[0];
                            photoCards.push(movedCard);
                            selectedPhotoIdx = photoCards.length - 1;
                            if (pPart === "del_photo") {{
                                photoCards.pop();
                                selectedPhotoIdx = photoCards.length > 0 ? photoCards.length - 1 : -1;
                                pushUndoSnapshot();
                                renderScene();
                                return;
                            }}
                            dragOp = pPart + "_pc:" + selectedPhotoIdx;
                            renderScene();
                            return;
                        }}
                    }}
                }}

                renderScene();
            }}

            function handlePointerMove(clientX, clientY) {{
                if (!dragOp) return;
                if (pointerStart && Math.hypot(clientX - pointerStart.x, clientY - pointerStart.y) > 4) {{
                    dragMovedEnough = true;
                }}
                if (!dragMovedEnough) return;

                const pt = toCanvasPt(clientX, clientY);
                if (dragOp === "pen" && currentStroke) {{
                    currentStroke.pts.push({{ x: pt.nx, y: pt.ny }});
                    renderScene();
                }} else if (dragOp === "eraser") {{
                    eraseAtNorm(pt.nx, pt.ny);
                    renderScene();
                }} else if (dragOp.includes("_txt:")) {{
                    const [part, idxS] = dragOp.split("_txt:");
                    const idxN = parseInt(idxS, 10);
                    if (textItems[idxN]) {{
                        applyStickerGesture(textItems[idxN], part, pt);
                        renderScene();
                    }}
                }} else if (dragOp.includes("_pc:")) {{
                    const [part, idxS] = dragOp.split("_pc:");
                    const idxN = parseInt(idxS, 10);
                    if (photoCards[idxN]) {{
                        applyPhotoGesture(photoCards[idxN], part, pt, fsImgs[photoCards[idxN].id]);
                        renderScene();
                    }}
                }}
            }}

            function handlePointerUp() {{
                if (!dragOp) return;
                if (dragMovedEnough && (dragOp === "pen" || dragOp === "eraser" || dragOp.includes("_txt:") || dragOp.includes("_pc:"))) {{
                    pushUndoSnapshot();
                }}
                dragOp = null;
                dragMovedEnough = false;
                showAlignGuideNow = false;
                currentStroke = null;
                pointerStart = null;
                renderScene();
            }}

            canvas.addEventListener("mousedown", function(e) {{
                handlePointerDown(e.clientX, e.clientY);
            }});
            canvas.addEventListener("mousemove", function(e) {{
                handlePointerMove(e.clientX, e.clientY);
            }});
            window.addEventListener("mouseup", function() {{
                handlePointerUp();
            }});

            canvas.addEventListener("wheel", function(e) {{
                e.preventDefault();
                if (drawTool !== "text") return;
                const delta = e.deltaY < 0 ? 0.12 : -0.12;
                if (selectedTextIdx >= 0 && textItems[selectedTextIdx]) {{
                    textItems[selectedTextIdx].scale = Math.max(0.5, Math.min(3.2, +((textItems[selectedTextIdx].scale || 1.0) + delta).toFixed(2)));
                    pushUndoSnapshot();
                }} else if (isFreeStyle && selectedPhotoIdx >= 0 && photoCards[selectedPhotoIdx]) {{
                    const pc = photoCards[selectedPhotoIdx];
                    pc.wScale = Math.max(0.25, Math.min(2.2, +((pc.wScale ?? 0.75) + delta).toFixed(2)));
                    pc.hScale = Math.max(0.25, Math.min(2.2, +((pc.hScale ?? 0.75) + delta).toFixed(2)));
                    pushUndoSnapshot();
                }}
                renderScene();
            }}, {{ passive: false }});

            canvas.addEventListener("touchstart", function(e) {{
                e.preventDefault();
                if (e.touches.length === 1) {{
                    const t0 = e.touches[0];
                    handlePointerDown(t0.clientX, t0.clientY);
                }} else if (drawTool === "text" && e.touches.length >= 2) {{
                    dragOp = null;
                    dragMovedEnough = false;
                    const t0 = e.touches[0];
                    const t1 = e.touches[1];
                    const dx = t1.clientX - t0.clientX;
                    const dy = t1.clientY - t0.clientY;
                    pinchStartDist = Math.hypot(dx, dy) || 1;
                    if (selectedTextIdx >= 0 && textItems[selectedTextIdx]) {{
                        pinchStartScale = textItems[selectedTextIdx].scale || 1.0;
                        pinchStartRad = Math.atan2(dy, dx);
                        pinchStartAngle = textItems[selectedTextIdx].angle || 0.0;
                    }} else if (isFreeStyle && selectedPhotoIdx >= 0 && photoCards[selectedPhotoIdx]) {{
                        const pc = photoCards[selectedPhotoIdx];
                        pinchStartW = pc.wScale ?? 0.75;
                        pinchStartH = pc.hScale ?? 0.75;
                        pinchStartRad = Math.atan2(dy, dx);
                        pinchStartAngle = pc.angle || 0.0;
                    }}
                }}
            }}, {{ passive: false }});

            canvas.addEventListener("touchmove", function(e) {{
                e.preventDefault();
                if (e.touches.length === 1) {{
                    const t0 = e.touches[0];
                    handlePointerMove(t0.clientX, t0.clientY);
                }} else if (drawTool === "text" && e.touches.length >= 2) {{
                    const t0 = e.touches[0];
                    const t1 = e.touches[1];
                    const dx = t1.clientX - t0.clientX;
                    const dy = t1.clientY - t0.clientY;
                    const dist = Math.hypot(dx, dy) || 1;
                    const rad = Math.atan2(dy, dx);
                    let dDeg = ((rad - pinchStartRad) * 180.0) / Math.PI;
                    if (selectedTextIdx >= 0 && textItems[selectedTextIdx]) {{
                        textItems[selectedTextIdx].scale = Math.max(0.4, Math.min(3.2, +(pinchStartScale * (dist / pinchStartDist)).toFixed(2)));
                        let nextAng = pinchStartAngle + dDeg;
                        while (nextAng > 180) nextAng -= 360;
                        while (nextAng < -180) nextAng += 360;
                        textItems[selectedTextIdx].angle = Math.abs(nextAng) <= 3.5 ? 0 : Math.round(nextAng);
                        showAlignGuideNow = (textItems[selectedTextIdx].angle === 0);
                    }} else if (isFreeStyle && selectedPhotoIdx >= 0 && photoCards[selectedPhotoIdx]) {{
                        const pc = photoCards[selectedPhotoIdx];
                        const ratio = dist / pinchStartDist;
                        pc.wScale = Math.max(0.25, Math.min(2.2, +(pinchStartW * ratio).toFixed(2)));
                        pc.hScale = Math.max(0.25, Math.min(2.2, +(pinchStartH * ratio).toFixed(2)));
                        let nextAng = pinchStartAngle + dDeg;
                        while (nextAng > 180) nextAng -= 360;
                        while (nextAng < -180) nextAng += 360;
                        pc.angle = Math.abs(nextAng) <= 3.5 ? 0 : Math.round(nextAng);
                    }}
                    renderScene();
                }}
            }}, {{ passive: false }});

            canvas.addEventListener("touchend", function(e) {{
                if (e.touches.length === 0 && dragOp) {{
                    handlePointerUp();
                }}
            }}, {{ passive: false }});
        }})();
        </script>
        """
        components.html(complete_stage_html, height=600)
    elif not st.session_state.wa_cam_active:
        st.info(f"Slot #{cur_slot} khaali hai. Upar '📷 Cam', '📁 Pic', ya '🧩 FreeStyle' dabayein.")

    # Multiple Photos Strip (#1 to #10)
    st.caption("Multiple Photos Strip (Slot chunein ya + se naya photo add karein):")
    ms_cols = st.columns(MAX_PICS + 1)
    for idx_m in range(1, MAX_PICS + 1):
        has_img = st.session_state.pic_bytes_store.get(idx_m) is not None
        lbl_m = f"#{idx_m}" if has_img else f"+{idx_m}"
        if ms_cols[idx_m - 1].button(
            lbl_m,
            key=f"wa_ms_slot_{idx_m}",
            use_container_width=True,
            type="primary" if idx_m == cur_slot else "secondary"
        ):
            st.session_state.active_photo_slot = idx_m
            st.rerun()

    if ms_cols[MAX_PICS].button("🗑", key="wa_ms_del_cur", help="Remove current photo", use_container_width=True):
        st.session_state.pic_bytes_store[cur_slot] = None
        st.rerun()

    added_slots_list = [i for i in range(1, MAX_PICS + 1) if st.session_state.pic_bytes_store.get(i) is not None]
    if added_slots_list:
        th_cols = st.columns(min(5, len(added_slots_list)))
        for t_i, s_no in enumerate(added_slots_list):
            with th_cols[t_i % len(th_cols)]:
                th_im = Image.open(io.BytesIO(st.session_state.pic_bytes_store[s_no])).convert("RGB")
                st.image(th_im, caption=f"Photo #{s_no}", use_container_width=True)

    st.markdown('</div>', unsafe_allow_html=True)

def persist_all_pictures():
    paths = []
    for slot_num in range(1, MAX_PICS + 1):
        raw_bytes = st.session_state.pic_bytes_store.get(slot_num)
        if raw_bytes is not None:
            img = Image.open(io.BytesIO(raw_bytes))
            save_path = os.path.join(IMG_DIR, f"{order_no}_{sub_no}_slot{slot_num}.png")
            img.save(save_path, format="PNG", optimize=False, compress_level=1)
            paths.append(save_path)
        else:
            paths.append("")
    return paths

def sync_all_items_state():
    for itm in ITEMS_LIST:
        st.session_state.item_measurements[itm] = read_item_df_from_inputs(itm)

def collect_all_measurements_df():
    sync_all_items_state()
    rows = []
    for itm in ITEMS_LIST:
        df_i = st.session_state.item_measurements[itm]
        sum_i = build_item_summary_text(df_i)
        for _, r in df_i.iterrows():
            h_val = str(r.get("HEAD", "") or "").strip()
            s_val = str(r.get("SIZE", "") or "").strip()
            if h_val or s_val:
                rows.append({
                    "ITEM": itm,
                    "HEAD": h_val,
                    "SIZE": s_val,
                    "SUMMARY": sum_i
                })
    if not rows:
        rows.append({"ITEM": st.session_state.selected_item, "HEAD": "", "SIZE": "", "SUMMARY": ""})
    return pd.DataFrame(rows)

def build_current_draft_payload():
    sync_all_items_state()
    return {
        "order_no": order_no,
        "sub_no": sub_no,
        "cus_name": cus_name,
        "salesman_name": str(salesman_name or "").strip(),
        "party_name": party_name,
        "mobile_no": mobile_no,
        "whatsapp_group": whatsapp_group,
        "party_code": party_code,
        "design_no": design_no,
        "measure_option": measure_option,
        "order_date": order_date.strftime("%d.%m.%Y"),
        "party_dly_date": party_dly_date.strftime("%d.%m.%Y"),
        "cus_dly_date": cus_dly_date.strftime("%d.%m.%Y"),
        "rate": rate,
        "fabric": fabric,
        "shirt_colour": shirt_colour,
        "upper_shade_no": upper_shade_no,
        "upper_fabric_name": upper_fabric_name,
        "lower_option": lower_option,
        "lower_shade_no": lower_shade_no,
        "lower_fabric_name": lower_fabric_name,
        "dupatta_colour": dupatta_colour,
        "dupatta_fabric_name": dupatta_fabric_name,
        "remarks_json": pd.Series(remarks_dict).to_json(),
        "status": status,
        "item_measurements_dict": {
            k: v.copy() for k, v in st.session_state.item_measurements.items()
        },
    }

st.markdown("---")

# --- SAVE SE PEHLE LIVE PDF PREVIEW SECTION (ON-DEMAND FOR SMOOTH ENTRY) ---
st.markdown('<div class="section-bar">PDF PREVIEW (SAVE KARNE SE PEHLE DETAIL CHECK KAREIN)</div>', unsafe_allow_html=True)
pv_c1, pv_c2, pv_c3 = st.columns([1.4, 1.4, 2.2])
with pv_c1:
    if st.button("Show / Refresh PDF Preview", key="btn_refresh_pdf_preview", use_container_width=True, disabled=is_order_locked):
        st.session_state.show_pdf_preview = True
        st.rerun()
with pv_c2:
    if st.button("Hide Preview", key="btn_toggle_pdf_preview", use_container_width=True, disabled=is_order_locked):
        st.session_state.show_pdf_preview = False
        st.rerun()

if not is_order_locked and st.session_state.show_pdf_preview:
    draft_data = build_current_draft_payload()
    draft_pdf_bytes = generate_ganpati_pdf(draft_data)
    preview_pages = render_pdf_preview_images(draft_pdf_bytes)

    with st.container():
        st.markdown('<div class="preview-box">', unsafe_allow_html=True)
        st.caption(
            f"Draft Check - Order #{order_no}/{sub_no} | Date: {order_date.strftime('%d.%m.%Y')} | "
            f"Salesman: {salesman_name.strip() or '-'} | Customer: {cus_name.strip() or '-'}"
        )
        if preview_pages:
            p_cols = st.columns(min(2, len(preview_pages)))
            for p_idx, p_img in enumerate(preview_pages):
                with p_cols[p_idx % len(p_cols)]:
                    st.image(p_img, caption=f"PDF Page {p_idx + 1} Preview (Before Save)", use_container_width=True)
        else:
            st.info(
                "Visual page image ke liye `pip install pypdfium2` chala sakte hain; filhaal niche se draft PDF download karke bhi check kar sakte hain:"
            )
        st.download_button(
            label="Download Draft PDF Preview (Before Saving)",
            data=draft_pdf_bytes,
            file_name=f"Preview_Order_{order_no}_{sub_no}.pdf",
            mime="application/pdf",
            key="dl_draft_pdf_preview"
        )
        st.markdown('</div>', unsafe_allow_html=True)

st.markdown("---")

# --- ROW 4: ACTION BUTTONS ---
b1, b2, b3, b4 = st.columns([1.3, 1.05, 1.05, 1.8])

def save_order_to_db(overwrite_id=None):
    all_img_paths = persist_all_pictures()
    measurements_df = collect_all_measurements_df()
    order_payload = {
        "order_no": order_no,
        "sub_no": sub_no,
        "cus_name": cus_name,
        "salesman_name": salesman_name.strip(),
        "party_name": party_name,
        "mobile_no": mobile_no,
        "whatsapp_group": whatsapp_group,
        "party_code": party_code,
        "design_no": design_no,
        "measure_option": measure_option,
        "order_date": order_date.strftime("%d.%m.%Y"),
        "party_dly_date": party_dly_date.strftime("%d.%m.%Y"),
        "cus_dly_date": cus_dly_date.strftime("%d.%m.%Y"),
        "rate": rate,
        "items_json": measurements_df.to_json(),
        "fabric": fabric,
        "shirt_colour": shirt_colour,
        "upper_shade_no": upper_shade_no,
        "upper_fabric_name": upper_fabric_name,
        "lower_option": lower_option,
        "lower_shade_no": lower_shade_no,
        "lower_fabric_name": lower_fabric_name,
        "dupatta_colour": dupatta_colour,
        "dupatta_fabric_name": dupatta_fabric_name,
        "remarks_json": pd.Series(remarks_dict).to_json(),
        "status": status,
    }
    for i in range(1, MAX_PICS + 1):
        order_payload[f"img{i}"] = all_img_paths[i - 1]
    order_payload["audio_path"] = saved_audio_path
    order_payload["video_path"] = active_video_path

    conn = get_db_conn()
    c = conn.cursor()
    if overwrite_id is not None:
        set_clause = ", ".join([f"{k} = ?" for k in order_payload.keys()])
        c.execute(f"UPDATE orders SET {set_clause} WHERE id = ?", (*order_payload.values(), int(overwrite_id)))
    else:
        placeholders = ", ".join(["?"] * len(order_payload))
        columns_sql = ", ".join(order_payload.keys())
        c.execute(f"INSERT INTO orders ({columns_sql}) VALUES ({placeholders})", tuple(order_payload.values()))
        st.session_state.editing_order_id = c.lastrowid
    conn.commit()
    conn.close()

    enriched_data = dict(order_payload)
    enriched_data["item_measurements_dict"] = {
        k: v.copy() for k, v in st.session_state.item_measurements.items()
    }
    return enriched_data, all_img_paths

if b1.button("Save, PDF & Group Share", use_container_width=True, type="primary", disabled=is_order_locked):
    saved_data, saved_img_paths = save_order_to_db(overwrite_id=st.session_state.editing_order_id)
    pdf_bytes = generate_ganpati_pdf(saved_data)
    st.session_state.last_saved_order = saved_data
    st.session_state.last_saved_imgs = saved_img_paths
    st.session_state.last_pdf_bytes = pdf_bytes
    st.success(f"Order #{order_no}/{sub_no} Saved! Niche se PDF aur alag-alag Pictures Group mein bhejne ke liye download/share karein:")

if b2.button("Save", use_container_width=True, disabled=is_order_locked):
    saved_data, saved_img_paths = save_order_to_db(overwrite_id=st.session_state.editing_order_id)
    st.session_state.last_saved_order = saved_data
    st.session_state.last_saved_imgs = saved_img_paths
    st.session_state.last_pdf_bytes = generate_ganpati_pdf(saved_data)
    st.success(f"Order #{order_no}/{sub_no} successfully saved!")

if b3.button("New / Clear", use_container_width=True):
    reset_form_for_new_order()
    st.rerun()

# --- WHATSAPP GROUP SHARE + PDF + SEPARATE PICTURES PANEL ---
if st.session_state.last_saved_order is not None and st.session_state.last_pdf_bytes is not None:
    s_ord = st.session_state.last_saved_order
    s_imgs = st.session_state.last_saved_imgs
    p_bytes = st.session_state.last_pdf_bytes

    st.markdown("---")
    grp_label = s_ord.get("whatsapp_group") or s_ord.get("party_name") or "Target WhatsApp Group"
    st.markdown(f'<div class="section-bar">SEND TO WHATSAPP GROUP: {grp_label} (PDF + SEPARATE PICTURES)</div>', unsafe_allow_html=True)

    wa_url = build_whatsapp_open_url(s_ord)
    grp_caption = build_group_caption_text(s_ord)

    sh_col1, sh_col2 = st.columns([1.4, 1.6])
    with sh_col1:
        st.download_button(
            label="1. Download Order Slip PDF (Ganpati Textiles Format)",
            data=p_bytes,
            file_name=f"Order_{s_ord['order_no']}_{s_ord['sub_no']}.pdf",
            mime="application/pdf",
            use_container_width=True,
            type="primary"
        )
        st.link_button(
            label="2. Open WhatsApp (Select Group & Send)",
            url=wa_url,
            use_container_width=True
        )
        st.text_input("Group Name to Search in WhatsApp:", value=grp_label, key="copy_grp_box")
        st.text_area("Order Summary Text (Copy if needed):", value=grp_caption, height=130, key="copy_msg_box")

    with sh_col2:
        st.markdown("**3. Separate Pictures (PDF ke saath alag se Group mein bhejne ke liye):**")
        valid_pic_slots = [
            (idx + 1, p) for idx, p in enumerate(s_imgs) if p and os.path.exists(p)
        ]
        if valid_pic_slots:
            pic_grid = st.columns(min(4, len(valid_pic_slots)))
            for g_idx, (slot_n, p_path) in enumerate(valid_pic_slots):
                with pic_grid[g_idx % len(pic_grid)]:
                    st.image(p_path, caption=f"Slot {slot_n}", use_container_width=True)
                    with open(p_path, "rb") as pf:
                        st.download_button(
                            label=f"Pic {slot_n}",
                            data=pf.read(),
                            file_name=f"Order_{s_ord['order_no']}_{s_ord['sub_no']}_Pic{slot_n}.png",
                            mime="image/png",
                            key=f"dl_sep_pic_{slot_n}",
                            use_container_width=True
                        )
        else:
            st.info("Is order mein koi picture attach nahi ki gayi.")
