import streamlit as st
import streamlit.components.v1 as components
import sqlite3
import json
import math
import pandas as pd
from datetime import datetime, date
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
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

# --- CUSTOM STYLING ---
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
if "pic_page" not in st.session_state:
    st.session_state.pic_page = 0
if "active_cam_slot" not in st.session_state:
    st.session_state.active_cam_slot = None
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
if "collage_banner_text" not in st.session_state:
    st.session_state.collage_banner_text = ""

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
    st.session_state.pic_page = 0
    st.session_state.active_cam_slot = None
    st.session_state.last_saved_order = None
    st.session_state.last_saved_imgs = []
    st.session_state.last_pdf_bytes = None
    st.session_state.collage_banner_text = ""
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

# --- IMAGE EDIT, TEXT ANNOTATION & PICCOLLAGE STUDIO HELPERS (TRUE COLOUR & HIGH PIXEL CLARITY) ---
def load_font(size_px):
    font_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
    ]
    for fp in font_candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size_px)
            except Exception:
                pass
    return ImageFont.load_default()

def draw_label_on_image(
    img,
    note_text="",
    x_pct=6,
    y_pct=84,
    font_size_pct=5,
    text_color="#FFEB3B",
    show_bg_box=True
):
    clean_text = (note_text or "").strip()
    if not clean_text:
        return img
    draw = ImageDraw.Draw(img)
    w, h = img.size
    base_dim = min(w, h)
    f_size = max(14, int(base_dim * (font_size_pct / 100.0)))
    font = load_font(f_size)

    pos_x = int(w * (x_pct / 100.0))
    pos_y = int(h * (y_pct / 100.0))

    bbox = draw.textbbox((pos_x, pos_y), clean_text, font=font)
    pad = max(6, int(f_size * 0.25))
    box_coords = (
        max(0, bbox[0] - pad),
        max(0, bbox[1] - pad),
        min(w, bbox[2] + pad),
        min(h, bbox[3] + pad),
    )

    if show_bg_box:
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ov_draw = ImageDraw.Draw(overlay)
        ov_draw.rectangle(box_coords, fill=(0, 0, 0, 180))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(img)

    draw.text((pos_x, pos_y), clean_text, fill=text_color, font=font)
    return img

def apply_photo_edits(
    raw_bytes,
    rotate_deg=0,
    flip_mode="None",
    zoom_factor=1.0,
    brightness=1.0,
    contrast=1.0,
    sharpness=1.0,
    note_text="",
    x_pct=8,
    y_pct=85,
    font_size_pct=5,
    text_color="#FFEB3B",
    show_bg_box=True
):
    img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")

    if rotate_deg in (90, 180, 270):
        img = img.rotate(-rotate_deg, expand=True)

    if flip_mode == "Horizontal":
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    elif flip_mode == "Vertical":
        img = img.transpose(Image.FLIP_TOP_BOTTOM)

    if zoom_factor and float(zoom_factor) > 1.0:
        zf = min(2.5, max(1.0, float(zoom_factor)))
        w, h = img.size
        cw = max(10, int(w / zf))
        ch = max(10, int(h / zf))
        left = max(0, (w - cw) // 2)
        top = max(0, (h - ch) // 2)
        img = img.crop((left, top, left + cw, top + ch)).resize((w, h), Image.Resampling.LANCZOS)

    if brightness != 1.0:
        img = ImageEnhance.Brightness(img).enhance(brightness)
    if contrast != 1.0:
        img = ImageEnhance.Contrast(img).enhance(contrast)
    if sharpness != 1.0:
        img = ImageEnhance.Sharpness(img).enhance(sharpness)

    img = draw_label_on_image(
        img,
        note_text=note_text,
        x_pct=x_pct,
        y_pct=y_pct,
        font_size_pct=font_size_pct,
        text_color=text_color,
        show_bg_box=show_bg_box
    )

    out_buf = io.BytesIO()
    img.save(out_buf, format="PNG", optimize=False, compress_level=1)
    return out_buf.getvalue(), img

def fit_image_cover_highres(pil_img, target_w, target_h):
    if target_w <= 0 or target_h <= 0:
        return pil_img
    src_w, src_h = pil_img.size
    if src_w <= 0 or src_h <= 0:
        return Image.new("RGB", (max(1, target_w), max(1, target_h)), (255, 255, 255))
    # Never upsample small images beyond original pixel density if it reduces sharpness; keep high quality cover
    scale = max(target_w / src_w, target_h / src_h)
    scaled_w = max(1, int(round(src_w * scale)))
    scaled_h = max(1, int(round(src_h * scale)))
    resized = pil_img.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)
    left = max(0, (scaled_w - target_w) // 2)
    top = max(0, (scaled_h - target_h) // 2)
    return resized.crop((left, top, left + target_w, top + target_h))

def build_piccollage_image(
    pic_store,
    selected_slots,
    layout_mode="Auto Grid",
    gap_px=14,
    outer_border_px=18,
    bg_hex="#FFFFFF",
    header_info="",
    collage_note="",
    note_color="#FFEB3B",
    note_size_pct=4,
    note_x_pct=5,
    note_y_pct=90,
    note_bg=True,
    sharpness=1.0,
):
    chosen_imgs = []
    for s_idx in selected_slots:
        b_data = pic_store.get(s_idx)
        if b_data is not None:
            try:
                chosen_imgs.append((s_idx, Image.open(io.BytesIO(b_data)).convert("RGB")))
            except Exception:
                pass

    if not chosen_imgs:
        return None

    count = len(chosen_imgs)
    if layout_mode == "1x2 Side-by-Side":
        cols, rows = 2, max(1, math.ceil(count / 2))
    elif layout_mode == "2x1 Top-Bottom":
        cols, rows = max(1, math.ceil(count / 2)), 2
    elif layout_mode == "2x2 (Up to 4)":
        cols, rows = 2, 2
    elif layout_mode == "2x3 (Up to 6)":
        cols, rows = 3, 2
    else:
        cols = 1 if count == 1 else (2 if count <= 4 else 3)
        rows = max(1, math.ceil(count / cols))

    # High-resolution cell canvas for crisp fabric & embroidery pixels
    max_src_dim = max(max(im.size) for _, im in chosen_imgs)
    cell_w = max(1200, min(1800, max_src_dim))
    cell_h = cell_w
    banner_h = 64 if (header_info or "").strip() else 0

    canvas_w = outer_border_px * 2 + cols * cell_w + max(0, cols - 1) * gap_px
    canvas_h = outer_border_px * 2 + banner_h + rows * cell_h + max(0, rows - 1) * gap_px

    canvas = Image.new("RGB", (canvas_w, canvas_h), bg_hex)
    draw = ImageDraw.Draw(canvas)

    if banner_h > 0:
        draw.rectangle([outer_border_px, outer_border_px, canvas_w - outer_border_px, outer_border_px + banner_h], fill="#1f4e78")
        hdr_font = load_font(24)
        draw.text((outer_border_px + 16, outer_border_px + 16), (header_info or "").strip(), fill="#FFFFFF", font=hdr_font)

    grid_top = outer_border_px + banner_h + (10 if banner_h > 0 else 0)
    tag_font = load_font(24)

    for idx_c, (slot_no, p_img) in enumerate(chosen_imgs[: cols * rows]):
        r_i = idx_c // cols
        c_i = idx_c % cols
        x_cell = outer_border_px + c_i * (cell_w + gap_px)
        y_cell = grid_top + r_i * (cell_h + gap_px)

        fitted = fit_image_cover_highres(p_img, cell_w, cell_h)
        if sharpness and float(sharpness) != 1.0:
            fitted = ImageEnhance.Sharpness(fitted).enhance(float(sharpness))
        canvas.paste(fitted, (x_cell, y_cell))

        badge_txt = f"#{slot_no}"
        draw.rectangle([x_cell + 12, y_cell + 12, x_cell + 68, y_cell + 46], fill="#0b2545")
        draw.text((x_cell + 20, y_cell + 16), badge_txt, fill="#FFFFFF", font=tag_font)

    canvas = draw_label_on_image(
        canvas,
        note_text=collage_note,
        x_pct=note_x_pct,
        y_pct=note_y_pct,
        font_size_pct=note_size_pct,
        text_color=note_color,
        show_bg_box=note_bg
    )

    buf = io.BytesIO()
    canvas.save(buf, format="PNG", optimize=False, compress_level=1)
    return buf.getvalue(), canvas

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

# --- ROW 3: UP TO 10 PICTURE SLOTS (TRUE COLOUR & ORIGINAL PIXEL QUALITY) ---
added_count = sum(1 for v in st.session_state.pic_bytes_store.values() if v is not None)
st.markdown(
    f'<div class="section-bar">DESIGN & FABRIC PICTURES ({added_count}/{MAX_PICS} ADDED - CLICK SLOT CAMERA TO OPEN)</div>',
    unsafe_allow_html=True
)

nav1, nav2, nav3, nav4 = st.columns([1.2, 1.4, 1.4, 2])
if nav1.button("Previous 4", use_container_width=True, disabled=(st.session_state.pic_page == 0 or is_order_locked)):
    st.session_state.pic_page -= 1
    st.session_state.active_cam_slot = None
    st.rerun()

if nav2.button("Next / Add More Pictures", use_container_width=True, disabled=(st.session_state.pic_page == 2 or is_order_locked)):
    st.session_state.pic_page += 1
    st.session_state.active_cam_slot = None
    st.rerun()

page_labels = {
    0: "Slots 1 - 4",
    1: "Slots 5 - 8",
    2: "Slots 9 - 10"
}
chosen_view = nav3.selectbox(
    "Slot Group",
    options=[0, 1, 2],
    index=st.session_state.pic_page,
    format_func=lambda x: page_labels[x],
    label_visibility="collapsed",
    disabled=is_order_locked
)
if chosen_view != st.session_state.pic_page:
    st.session_state.pic_page = chosen_view
    st.session_state.active_cam_slot = None
    st.rerun()

slot_badges = " ".join([
    f"[Slot {i}: {'OK' if st.session_state.pic_bytes_store[i] else 'Empty'}]"
    for i in range(1, MAX_PICS + 1)
])
st.caption(f"Slots Status: {slot_badges}")

start_slot = st.session_state.pic_page * 4 + 1
end_slot = min(start_slot + 3, MAX_PICS)
visible_slots = list(range(start_slot, end_slot + 1))

img_cols = st.columns(4)
for col_idx, slot_num in enumerate(visible_slots):
    with img_cols[col_idx]:
        st.markdown(f"**Picture Slot {slot_num}**")

        if st.session_state.active_cam_slot == slot_num and not is_order_locked:
            if st.button("Close Camera", key=f"close_cam_{slot_num}", use_container_width=True):
                st.session_state.active_cam_slot = None
                st.rerun()
            cam_file = st.camera_input(
                f"Take Photo {slot_num}",
                key=f"pic_cam_single_{slot_num}"
            )
            if cam_file is not None:
                st.session_state.pic_bytes_store[slot_num] = cam_file.getvalue()
                st.session_state.active_cam_slot = None
                st.rerun()
        else:
            if st.button("Open Camera", key=f"open_cam_{slot_num}", use_container_width=True, disabled=is_order_locked):
                st.session_state.active_cam_slot = slot_num
                st.rerun()

        up_file = st.file_uploader(
            f"Upload Picture {slot_num}",
            type=["jpg", "jpeg", "png"],
            key=f"pic_up_single_{slot_num}",
            disabled=is_order_locked
        )
        if up_file is not None and not is_order_locked:
            st.session_state.pic_bytes_store[slot_num] = up_file.getvalue()

        current_bytes = st.session_state.pic_bytes_store.get(slot_num)
        if current_bytes is not None:
            preview_img = Image.open(io.BytesIO(current_bytes)).convert("RGB")
            st.image(preview_img, use_container_width=True)

            act_c1, act_c2 = st.columns(2)
            with act_c1:
                with st.expander("Enlarge"):
                    st.image(preview_img, use_container_width=True)
            with act_c2:
                if st.button("Remove", key=f"rem_pic_{slot_num}", use_container_width=True, disabled=is_order_locked):
                    st.session_state.pic_bytes_store[slot_num] = None
                    st.rerun()

# --- SINGLE PICCOLLAGE STUDIO SECTION (EXACT COLOUR + HIGH PIXEL CLARITY + TEXT WRITE) ---
st.markdown("---")
st.markdown('<div class="section-bar">PICCOLLAGE STUDIO - EXACT COLOUR, HIGH PIXEL & TEXT WRITE</div>', unsafe_allow_html=True)

available_slots = [i for i in range(1, MAX_PICS + 1) if st.session_state.pic_bytes_store.get(i) is not None]
if is_order_locked:
    st.info("Order start karne ke baad PicCollage Studio open ho jayega.")
elif not available_slots:
    st.info("Photo edit ya collage banane ke liye upar kisi bhi Picture Slot mein photo upload karein ya camera se lein.")
else:
    pc_left, pc_right = st.columns([1.25, 1.35])

    with pc_left:
        selected_collage_slots = st.multiselect(
            "Collage mein kaun-kaun si photos jodni hain:",
            options=available_slots,
            default=available_slots[: min(4, len(available_slots))],
            format_func=lambda x: f"Slot {x}",
            key="pc_selected_slots"
        )
        lc1, lc2, lc3 = st.columns(3)
        collage_layout = lc1.selectbox(
            "Collage Layout",
            ["Auto Grid", "2x2 (Up to 4)", "2x3 (Up to 6)", "1x2 Side-by-Side", "2x1 Top-Bottom"],
            key="pc_layout_mode"
        )
        gap_val = lc2.slider("Photo Gap (px)", 0, 40, 12, key="pc_gap_px")
        border_val = lc3.slider("Outer Frame (px)", 0, 40, 16, key="pc_border_px")

        fc1, fc2, fc3 = st.columns(3)
        bg_choice = fc1.selectbox(
            "Frame Colour",
            ["White", "Cream", "Soft Blue", "Navy", "Black"],
            key="pc_bg_choice"
        )
        bg_hex_map = {
            "White": "#FFFFFF",
            "Cream": "#FFF8E7",
            "Soft Blue": "#DCEBFA",
            "Navy": "#102A43",
            "Black": "#111111",
        }
        # Default 1.0 = exact original sharpness & colour without artificial shift
        collage_sharp = fc2.slider("Sharpness (1.0=Exact)", 0.8, 1.6, 1.0, 0.1, key="pc_sharpness")
        include_order_strip = fc3.checkbox("Top Header Strip", value=True, key="pc_show_hdr")

        st.markdown("**Quick Tailor Tags (Click karke Collage Text mein add karein):**")
        qt1, qt2, qt3, qt4 = st.columns(4)
        for q_btn, q_tag in [
            (qt1, "AS PER PICTURE"),
            (qt2, "SHADE MATCH"),
            (qt3, "LOWER / DUPATTA"),
            (qt4, "NO PADDING"),
        ]:
            if q_btn.button(f"+ {q_tag}", key=f"qtag_{q_tag}", use_container_width=True):
                cur_n = st.session_state.get("collage_banner_text", "").strip()
                st.session_state.collage_banner_text = f"{cur_n} | {q_tag}".strip(" |")
                st.rerun()

        collage_note_txt = st.text_input(
            "Collage / Photo par likhne ke liye Text:",
            value=st.session_state.collage_banner_text,
            placeholder="e.g. As Per Picture / Neck 7in / Shade #102",
            key="pc_note_input"
        )
        st.session_state.collage_banner_text = collage_note_txt

        nc1, nc2, nc3 = st.columns(3)
        c_txt_col = nc1.color_picker("Text Colour", value="#FFEB3B", key="pc_txt_color")
        c_txt_sz = nc2.slider("Text Size (%)", 2, 12, 4, key="pc_txt_size")
        c_txt_bg = nc3.checkbox("Dark Box", value=True, key="pc_txt_bg")

        np1, np2 = st.columns(2)
        c_txt_x = np1.slider("Text Left-Right (%)", 0, 85, 5, key="pc_txt_x")
        c_txt_y = np2.slider("Text Top-Bottom (%)", 0, 92, 88, key="pc_txt_y")

        with st.expander("Single Photo Edit (Rotate / Flip / Zoom / Brightness / Contrast / Sharpness)", expanded=False):
            edit_slot_no = st.selectbox(
                "Kaun si photo edit karni hai?",
                options=available_slots,
                format_func=lambda x: f"Slot {x}",
                key="pc_single_edit_slot"
            )
            se1, se2, se3 = st.columns(3)
            s_rot = se1.selectbox("Rotate", [0, 90, 180, 270], key="pc_s_rot")
            s_flip = se2.selectbox("Flip", ["None", "Horizontal", "Vertical"], key="pc_s_flip")
            s_zoom = se3.slider("Zoom", 1.0, 2.0, 1.0, 0.1, key="pc_s_zoom")

            se4, se5, se6 = st.columns(3)
            s_br = se4.slider("Brightness", 0.7, 1.4, 1.0, 0.1, key="pc_s_br")
            s_ct = se5.slider("Contrast", 0.7, 1.4, 1.0, 0.1, key="pc_s_ct")
            s_sh = se6.slider("Sharpness", 0.8, 1.6, 1.0, 0.1, key="pc_s_sh")

            if st.button(f"Apply Edit to Slot {edit_slot_no}", use_container_width=True, key="pc_apply_single_edit"):
                raw_s = st.session_state.pic_bytes_store.get(edit_slot_no)
                if raw_s is not None:
                    new_s_bytes, _ = apply_photo_edits(
                        raw_s,
                        rotate_deg=s_rot,
                        flip_mode=s_flip,
                        zoom_factor=s_zoom,
                        brightness=s_br,
                        contrast=s_ct,
                        sharpness=s_sh,
                        note_text="",
                    )
                    st.session_state.pic_bytes_store[edit_slot_no] = new_s_bytes
                    st.success(f"Slot {edit_slot_no} update ho gaya!")
                    st.rerun()

    with pc_right:
        hdr_strip_str = ""
        if include_order_strip:
            hdr_strip_str = f"GANPATI TEXTILES | Order #{order_no}/{sub_no} | {cus_name.strip() or 'Customer'} | {design_no.strip()}"

        collage_bytes, collage_img = build_piccollage_image(
            st.session_state.pic_bytes_store,
            selected_collage_slots,
            layout_mode=collage_layout,
            gap_px=gap_val,
            outer_border_px=border_val,
            bg_hex=bg_hex_map.get(bg_choice, "#FFFFFF"),
            header_info=hdr_strip_str,
            collage_note=collage_note_txt,
            note_color=c_txt_col,
            note_size_pct=c_txt_sz,
            note_x_pct=c_txt_x,
            note_y_pct=c_txt_y,
            note_bg=c_txt_bg,
            sharpness=collage_sharp,
        )

        if collage_img is not None and collage_bytes is not None:
            st.image(collage_img, caption="Live PicCollage Preview (True Colour & High Pixel)", use_container_width=True)
            ca1, ca2 = st.columns(2)
            ca1.download_button(
                label="Download Collage PNG",
                data=collage_bytes,
                file_name=f"Order_{order_no}_{sub_no}_PicCollage.png",
                mime="image/png",
                use_container_width=True,
                type="primary",
                key="dl_piccollage_png"
            )
            empty_slots = [i for i in range(1, MAX_PICS + 1) if st.session_state.pic_bytes_store.get(i) is None]
            target_save_slot = empty_slots[0] if empty_slots else MAX_PICS
            if ca2.button(f"Save Collage to Slot {target_save_slot}", use_container_width=True, key="save_collage_to_slot"):
                st.session_state.pic_bytes_store[target_save_slot] = collage_bytes
                st.success(f"Collage Slot {target_save_slot} mein set ho gaya! Ab Save dabane par order ke saath save ho jayega.")
                st.rerun()
        else:
            st.warning("Kam se kam 1 photo select karein.")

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