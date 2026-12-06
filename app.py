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

try:
    import pypdfium2 as pdfium
    HAS_PDFIUM = True
except Exception:
    HAS_PDFIUM = False

# --- PAGE CONFIG ---
st.set_page_config(page_title="Ganpati Textiles - Custom Order Entry", layout="wide")

# --- CUSTOM STYLING + FULL-SCREEN MOBILE CAMERA, VIDEO, AUDIO & EDITOR ---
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
    .slot-card {
        background-color: #eef6fc;
        border: 2px solid #2b547e;
        border-radius: 8px;
        padding: 8px;
        margin-bottom: 8px;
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
    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.25rem !important;
            padding-right: 0.25rem !important;
            padding-top: 0.35rem !important;
            padding-bottom: 1rem !important;
            max-width: 100vw !important;
        }
        div[data-testid="stIFrame"] > iframe {
            width: 100% !important;
            min-height: 78dvh !important;
        }
        div[data-testid="stHorizontalBlock"] {
            flex-wrap: wrap !important;
            gap: 4px !important;
        }
        div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
            min-width: 0 !important;
            flex: 1 1 auto !important;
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
DEFAULT_VISIBLE_SLOTS = 4
os.makedirs(IMG_DIR, exist_ok=True)
os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(VIDEO_DIR, exist_ok=True)

IS_CLOUD_HOST = bool(os.environ.get("RENDER") or os.environ.get("STREAMLIT_SHARING_MODE"))

def get_db_conn():
    return sqlite3.connect(DB_FILE, check_same_thread=False)

def get_active_img_dir():
    chosen = str(st.session_state.get("f_img_save_dir") or "").strip()
    target_dir = chosen if chosen else IMG_DIR
    try:
        os.makedirs(target_dir, exist_ok=True)
        return target_dir
    except Exception:
        os.makedirs(IMG_DIR, exist_ok=True)
        return IMG_DIR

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
if "visible_pic_slots" not in st.session_state:
    st.session_state.visible_pic_slots = DEFAULT_VISIBLE_SLOTS
if "active_photo_slot" not in st.session_state:
    st.session_state.active_photo_slot = 1
if "wa_stage_open" not in st.session_state:
    st.session_state.wa_stage_open = False
if "wa_start_in_cam" not in st.session_state:
    st.session_state.wa_start_in_cam = False
if "wa_initial_mode" not in st.session_state:
    st.session_state.wa_initial_mode = "photo"
if "wa_gallery_active" not in st.session_state:
    st.session_state.wa_gallery_active = False
if "cam_session_counter" not in st.session_state:
    st.session_state.cam_session_counter = 1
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
if "loaded_audio_path" not in st.session_state:
    st.session_state.loaded_audio_path = ""
if "last_saved_order" not in st.session_state:
    st.session_state.last_saved_order = None
if "last_saved_imgs" not in st.session_state:
    st.session_state.last_saved_imgs = []
if "last_pdf_bytes" not in st.session_state:
    st.session_state.last_pdf_bytes = None
if "direct_db_save_notice" not in st.session_state:
    st.session_state.direct_db_save_notice = ""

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
    "f_img_save_dir": IMG_DIR,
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
    st.session_state.loaded_audio_path = ""
    st.session_state.pic_bytes_store = {i: None for i in range(1, MAX_PICS + 1)}
    st.session_state.visible_pic_slots = DEFAULT_VISIBLE_SLOTS
    st.session_state.active_photo_slot = 1
    st.session_state.wa_stage_open = False
    st.session_state.wa_start_in_cam = False
    st.session_state.wa_initial_mode = "photo"
    st.session_state.wa_gallery_active = False
    st.session_state.cam_session_counter += 1
    st.session_state.last_saved_order = None
    st.session_state.last_saved_imgs = []
    st.session_state.last_pdf_bytes = None
    st.session_state.direct_db_save_notice = ""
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
    st.session_state.loaded_audio_path = str(r.get("audio_path") or "")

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
    max_loaded_slot = DEFAULT_VISIBLE_SLOTS
    for slot_i in range(1, MAX_PICS + 1):
        p_str = str(r.get(f"img{slot_i}") or "")
        if p_str and os.path.exists(p_str):
            try:
                with open(p_str, "rb") as imf:
                    st.session_state.pic_bytes_store[slot_i] = imf.read()
                if slot_i > max_loaded_slot:
                    max_loaded_slot = slot_i
            except Exception:
                pass
    st.session_state.visible_pic_slots = max_loaded_slot

def encode_jpeg_b64(raw_bytes, max_w=960):
    img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    if img.width > max_w:
        ratio = max_w / float(img.width)
        img = img.resize((max_w, int(img.height * ratio)), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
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

# --- ROW 2: ITEM + HEAD + SIZE INPUTS (LEFT) | UPPER / LOWER / DUPATTA + REMARKS (RIGHT) ---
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

st.markdown("---")

# --- SINGLE UNIFIED SCREEN: 4 VISIBLE SLOTS (UP TO 10) + GALLERY + PC SAVE FOLDER + CAMERA + DOWNLOAD ---
cur_slot = st.session_state.active_photo_slot
if cur_slot not in range(1, MAX_PICS + 1):
    cur_slot = 1
    st.session_state.active_photo_slot = 1

st.markdown('<div class="section-bar">ORDER PHOTO / CAMERA (4 SLOTS SHOWN, UP TO 10 SLOTS)</div>', unsafe_allow_html=True)

def read_all_items_for_db():
    rows = []
    for itm in ITEMS_LIST:
        df_i = st.session_state.item_measurements[itm]
        sum_i = build_item_summary_text(df_i)
        for _, r in df_i.iterrows():
            h_val = str(r.get("HEAD", "") or "").strip()
            s_val = str(r.get("SIZE", "") or "").strip()
            if h_val or s_val:
                rows.append({"ITEM": itm, "HEAD": h_val, "SIZE": s_val, "SUMMARY": sum_i})
    if not rows:
        rows.append({"ITEM": st.session_state.selected_item, "HEAD": "", "SIZE": "", "SUMMARY": ""})
    return pd.DataFrame(rows)

def ensure_order_row_and_get_id(conn, c, ord_n, sub_n, extra_updates=None):
    edit_id = st.session_state.editing_order_id
    if edit_id is not None:
        if extra_updates:
            set_clause = ", ".join([f"{k} = ?" for k in extra_updates.keys()])
            c.execute(f"UPDATE orders SET {set_clause} WHERE id = ?", (*extra_updates.values(), int(edit_id)))
        return int(edit_id)

    ord_dt_obj = st.session_state.get("f_order_date") or date.today()
    p_dt_obj = st.session_state.get("f_party_dly_date") or date.today()
    c_dt_obj = st.session_state.get("f_cus_dly_date") or date.today()
    rem_now = {str(i): str(st.session_state.get(f"rem_{i}") or "") for i in range(1, 11)}
    meas_df = read_all_items_for_db()
    up_fab = str(st.session_state.get("f_upper_fabric_name") or "")

    payload = {
        "order_no": ord_n,
        "sub_no": sub_n,
        "cus_name": str(st.session_state.get("f_cus_name") or ""),
        "salesman_name": str(st.session_state.get("f_salesman_name") or "").strip(),
        "party_name": str(st.session_state.get("f_party_name") or ""),
        "mobile_no": str(st.session_state.get("f_mobile_no") or ""),
        "whatsapp_group": str(st.session_state.get("f_whatsapp_group") or ""),
        "party_code": str(st.session_state.get("f_party_code") or ""),
        "design_no": str(st.session_state.get("f_design_no") or ""),
        "measure_option": str(st.session_state.get("f_measure_option") or "Ready Measurement"),
        "order_date": ord_dt_obj.strftime("%d.%m.%Y"),
        "party_dly_date": p_dt_obj.strftime("%d.%m.%Y"),
        "cus_dly_date": c_dt_obj.strftime("%d.%m.%Y"),
        "rate": float(st.session_state.get("f_rate") or 0.0),
        "items_json": meas_df.to_json(),
        "fabric": up_fab,
        "shirt_colour": str(st.session_state.get("f_shirt_colour") or ""),
        "upper_shade_no": str(st.session_state.get("f_upper_shade_no") or ""),
        "upper_fabric_name": up_fab,
        "lower_option": str(st.session_state.get("f_lower_option") or ""),
        "lower_shade_no": str(st.session_state.get("f_lower_shade_no") or ""),
        "lower_fabric_name": str(st.session_state.get("f_lower_fabric_name") or ""),
        "dupatta_colour": str(st.session_state.get("f_dupatta_colour") or ""),
        "dupatta_fabric_name": str(st.session_state.get("f_dupatta_fabric_name") or ""),
        "remarks_json": pd.Series(rem_now).to_json(),
        "status": str(st.session_state.get("f_status") or "Yet to Order"),
        "audio_path": st.session_state.loaded_audio_path or "",
        "video_path": st.session_state.loaded_video_path or "",
    }
    if extra_updates:
        payload.update(extra_updates)

    placeholders = ", ".join(["?"] * len(payload))
    cols_sql = ", ".join(payload.keys())
    c.execute(f"INSERT INTO orders ({cols_sql}) VALUES ({placeholders})", tuple(payload.values()))
    st.session_state.editing_order_id = c.lastrowid
    return int(st.session_state.editing_order_id)

def save_single_edited_photo_to_db(slot_num, raw_bytes):
    img = Image.open(io.BytesIO(raw_bytes))
    ord_n = str(st.session_state.get("f_order_no") or get_next_order_no())
    sub_n = str(st.session_state.get("f_sub_no") or "1")
    active_img_dir = get_active_img_dir()
    save_path = os.path.join(active_img_dir, f"{ord_n}_{sub_n}_slot{slot_num}.png")
    img.save(save_path, format="PNG", optimize=False, compress_level=1)
    st.session_state.pic_bytes_store[slot_num] = raw_bytes
    if slot_num > st.session_state.visible_pic_slots:
        st.session_state.visible_pic_slots = min(MAX_PICS, slot_num)

    conn = get_db_conn()
    c = conn.cursor()
    ensure_order_row_and_get_id(conn, c, ord_n, sub_n, extra_updates={f"img{slot_num}": save_path})
    conn.commit()
    conn.close()
    return save_path

def clear_photo_slot_from_form_and_db(slot_num):
    st.session_state.pic_bytes_store[slot_num] = None
    if st.session_state.editing_order_id is not None:
        conn = get_db_conn()
        c = conn.cursor()
        c.execute(f"UPDATE orders SET img{slot_num} = ? WHERE id = ?", ("", int(st.session_state.editing_order_id)))
        conn.commit()
        conn.close()
    st.session_state.direct_db_save_notice = f"Photo #{slot_num} cleared."

def save_recorded_media_to_db(kind, raw_bytes):
    ord_n = str(st.session_state.get("f_order_no") or get_next_order_no())
    sub_n = str(st.session_state.get("f_sub_no") or "1")
    if kind == "video":
        save_path = os.path.join(VIDEO_DIR, f"{ord_n}_{sub_n}_video.webm")
        with open(save_path, "wb") as vf:
            vf.write(raw_bytes)
        st.session_state.loaded_video_path = save_path
        conn = get_db_conn()
        c = conn.cursor()
        ensure_order_row_and_get_id(conn, c, ord_n, sub_n, extra_updates={"video_path": save_path})
        conn.commit()
        conn.close()
        return save_path
    else:
        save_path = os.path.join(AUDIO_DIR, f"{ord_n}_{sub_n}_voice.webm")
        with open(save_path, "wb") as af:
            af.write(raw_bytes)
        st.session_state.loaded_audio_path = save_path
        conn = get_db_conn()
        c = conn.cursor()
        ensure_order_row_and_get_id(conn, c, ord_n, sub_n, extra_updates={"audio_path": save_path})
        conn.commit()
        conn.close()
        return save_path

def clear_saved_media_from_form_and_db(kind):
    if kind == "video":
        st.session_state.loaded_video_path = ""
        if st.session_state.editing_order_id is not None:
            conn = get_db_conn()
            c = conn.cursor()
            c.execute("UPDATE orders SET video_path = ? WHERE id = ?", ("", int(st.session_state.editing_order_id)))
            conn.commit()
            conn.close()
        st.session_state.direct_db_save_notice = "Saved video cleared."
    else:
        st.session_state.loaded_audio_path = ""
        if st.session_state.editing_order_id is not None:
            conn = get_db_conn()
            c = conn.cursor()
            c.execute("UPDATE orders SET audio_path = ? WHERE id = ?", ("", int(st.session_state.editing_order_id)))
            conn.commit()
            conn.close()
        st.session_state.direct_db_save_notice = "Saved voice note cleared."

def open_stage_in_media_mode(mode_name, slot_num=None, auto_cam=True):
    if slot_num is not None and slot_num in range(1, MAX_PICS + 1):
        st.session_state.active_photo_slot = slot_num
    st.session_state.wa_stage_open = True
    st.session_state.wa_start_in_cam = auto_cam
    st.session_state.wa_initial_mode = mode_name
    st.session_state.wa_gallery_active = False
    st.session_state.cam_session_counter += 1

# Handle direct photo save into DB and slot
direct_b64_param = st.query_params.get("direct_save_pic_b64", "")
direct_slot_param = st.query_params.get("direct_save_pic_slot", "")
if direct_b64_param:
    try:
        target_s = int(direct_slot_param) if str(direct_slot_param).isdigit() else cur_slot
        if target_s not in range(1, MAX_PICS + 1):
            target_s = cur_slot
        raw_decoded = base64.b64decode(str(direct_b64_param).split(",")[-1])
        if raw_decoded:
            saved_p = save_single_edited_photo_to_db(target_s, raw_decoded)
            st.session_state.active_photo_slot = target_s
            st.session_state.wa_stage_open = False
            st.session_state.wa_start_in_cam = False
            st.session_state.wa_initial_mode = "photo"
            st.session_state.wa_gallery_active = False
            st.session_state.cam_session_counter += 1
            st.session_state.direct_db_save_notice = f"Photo #{target_s} saved to Slot #{target_s} and order DB ({saved_p})."
            st.query_params.pop("direct_save_pic_b64", None)
            st.query_params.pop("direct_save_pic_slot", None)
            st.rerun()
    except Exception:
        pass

# Handle direct video or voice note save into DB
direct_media_b64 = st.query_params.get("direct_save_media_b64", "")
direct_media_kind = st.query_params.get("direct_save_media_kind", "")
if direct_media_b64 and direct_media_kind in ("video", "audio"):
    try:
        media_raw = base64.b64decode(str(direct_media_b64).split(",")[-1])
        if media_raw:
            saved_m_path = save_recorded_media_to_db(direct_media_kind, media_raw)
            st.session_state.wa_stage_open = False
            st.session_state.wa_start_in_cam = False
            st.session_state.wa_initial_mode = "photo"
            st.session_state.wa_gallery_active = False
            st.session_state.cam_session_counter += 1
            label_m = "Recorded video" if direct_media_kind == "video" else "Voice note"
            st.session_state.direct_db_save_notice = f"{label_m} directly saved to order database ({os.path.basename(saved_m_path)})."
            st.query_params.pop("direct_save_media_b64", None)
            st.query_params.pop("direct_save_media_kind", None)
            st.rerun()
    except Exception:
        pass

saved_audio_path = st.session_state.loaded_audio_path or ""
active_video_path = st.session_state.loaded_video_path or ""

if st.session_state.direct_db_save_notice:
    st.success(st.session_state.direct_db_save_notice)

if is_order_locked:
    st.info("Order start karne ke baad camera, video, audio aur photo screen open ho jayegi.")
else:
    if not st.session_state.wa_stage_open:
        top_p1, top_p2, top_p3 = st.columns([1.4, 1.4, 2.2])
        if top_p1.button("Open Camera Screen", key="btn_open_wa_cam_screen", type="primary", use_container_width=True):
            open_stage_in_media_mode("photo", slot_num=cur_slot, auto_cam=True)
            st.rerun()
        if top_p2.button("Open Photo / Gallery Screen", key="btn_open_wa_gal_screen", use_container_width=True):
            st.session_state.wa_stage_open = True
            st.session_state.wa_start_in_cam = False
            st.session_state.wa_initial_mode = "photo"
            st.session_state.wa_gallery_active = True
            st.rerun()
        with top_p3:
            st.text_input("PC / Laptop Save Folder Path:", key="f_img_save_dir", label_visibility="collapsed", placeholder="PC/Laptop save folder path")

        st.caption(f"Showing {st.session_state.visible_pic_slots} of {MAX_PICS} picture slots | Save Folder: {get_active_img_dir()}")

        # Always display 4 slots by default (expandable up to 10 slots) across mobile and laptop
        vis_count = max(DEFAULT_VISIBLE_SLOTS, min(MAX_PICS, int(st.session_state.visible_pic_slots)))
        slot_grid = st.columns(2)
        for idx_s in range(vis_count):
            s_no = idx_s + 1
            with slot_grid[idx_s % 2]:
                st.markdown('<div class="slot-card">', unsafe_allow_html=True)
                st.markdown(f"**Slot #{s_no}**")
                s_bytes = st.session_state.pic_bytes_store.get(s_no)
                if s_bytes is not None:
                    th_im = Image.open(io.BytesIO(s_bytes)).convert("RGB")
                    st.image(th_im, use_container_width=True)
                else:
                    st.info(f"Slot #{s_no} Empty")

                sb_a, sb_b, sb_c = st.columns(3)
                if sb_a.button("Camera", key=f"slot_cam_{s_no}", use_container_width=True):
                    open_stage_in_media_mode("photo", slot_num=s_no, auto_cam=True)
                    st.rerun()
                if sb_b.button("Edit", key=f"slot_edit_{s_no}", use_container_width=True):
                    open_stage_in_media_mode("photo", slot_num=s_no, auto_cam=False)
                    st.rerun()
                if sb_c.button("Clear", key=f"slot_clear_{s_no}", use_container_width=True):
                    clear_photo_slot_from_form_and_db(s_no)
                    st.rerun()

                if s_bytes is not None:
                    st.download_button(
                        label=f"Download Slot #{s_no}",
                        data=s_bytes,
                        file_name=f"Order_{order_no}_{sub_no}_Slot{s_no}.png",
                        mime="image/png",
                        key=f"dl_slot_photo_{s_no}",
                        use_container_width=True
                    )

                gal_one = st.file_uploader(
                    f"Gallery Slot #{s_no}",
                    type=["jpg", "jpeg", "png"],
                    key=f"slot_gal_up_{s_no}",
                    label_visibility="collapsed"
                )
                if gal_one is not None:
                    save_single_edited_photo_to_db(s_no, gal_one.getvalue())
                    st.session_state.direct_db_save_notice = f"Gallery photo saved to Slot #{s_no}."
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)

        exp_c1, exp_c2 = st.columns([1.6, 1.6])
        if st.session_state.visible_pic_slots < MAX_PICS:
            next_vis = min(MAX_PICS, st.session_state.visible_pic_slots + 2)
            if exp_c1.button(f"+ Add More Slots ({st.session_state.visible_pic_slots} -> {next_vis} of {MAX_PICS})", key="btn_add_more_pic_slots", use_container_width=True):
                st.session_state.visible_pic_slots = next_vis
                st.rerun()
        if st.session_state.visible_pic_slots > DEFAULT_VISIBLE_SLOTS:
            if exp_c2.button("Show Only 4 Slots", key="btn_show_only_4_slots", use_container_width=True):
                st.session_state.visible_pic_slots = DEFAULT_VISIBLE_SLOTS
                st.rerun()

        # Quick preview of saved video and voice note with Clear / Re-record buttons right on the order form
        has_vid = bool(active_video_path and os.path.exists(active_video_path))
        has_aud = bool(saved_audio_path and os.path.exists(saved_audio_path))
        if has_vid or has_aud:
            st.markdown('<div class="preview-box"><b>Saved Video & Voice Note Preview</b></div>', unsafe_allow_html=True)
            mp1, mp2 = st.columns(2)
            if has_vid:
                with mp1:
                    st.caption(f"Video: {os.path.basename(active_video_path)}")
                    st.video(active_video_path)
                    vc1, vc2 = st.columns(2)
                    if vc1.button("Clear Video", key="btn_clear_form_video", use_container_width=True):
                        clear_saved_media_from_form_and_db("video")
                        st.rerun()
                    if vc2.button("Re-record Video", key="btn_rerec_form_video", use_container_width=True):
                        open_stage_in_media_mode("video")
                        st.rerun()
            if has_aud:
                with mp2:
                    st.caption(f"Voice Note: {os.path.basename(saved_audio_path)}")
                    st.audio(saved_audio_path)
                    ac1, ac2 = st.columns(2)
                    if ac1.button("Clear Audio", key="btn_clear_form_audio", use_container_width=True):
                        clear_saved_media_from_form_and_db("audio")
                        st.rerun()
                    if ac2.button("Re-record Audio", key="btn_rerec_form_audio", use_container_width=True):
                        open_stage_in_media_mode("audio")
                        st.rerun()
    elif st.session_state.wa_gallery_active:
        gal_files = st.file_uploader(
            "Gallery Photo",
            type=["jpg", "jpeg", "png"],
            accept_multiple_files=True,
            key=f"wa_inline_gal_{cur_slot}",
            label_visibility="collapsed"
        )
        if gal_files:
            target_idx = cur_slot
            for gf in gal_files:
                while target_idx <= MAX_PICS and target_idx != cur_slot and st.session_state.pic_bytes_store.get(target_idx) is not None:
                    target_idx += 1
                if target_idx <= MAX_PICS:
                    save_single_edited_photo_to_db(target_idx, gf.getvalue())
                    target_idx += 1
            st.session_state.wa_gallery_active = False
            st.session_state.wa_start_in_cam = False
            st.rerun()
    else:
        cur_raw_bytes = st.session_state.pic_bytes_store.get(cur_slot)
        init_b64 = "" if st.session_state.wa_start_in_cam or cur_raw_bytes is None else encode_jpeg_b64(cur_raw_bytes, max_w=960)
        js_init_b64 = json.dumps(init_b64)
        js_auto_cam = "true" if st.session_state.wa_start_in_cam else "false"
        js_init_mode = json.dumps(st.session_state.wa_initial_mode or "photo")
        stage_key_id = f"unified_{cur_slot}_{st.session_state.cam_session_counter}"

        # Stage opens directly into requested media mode (photo / video / audio) and saves straight to DB
        unified_canvas_html = f"""
        <div id="fullStageRoot_{stage_key_id}" style="position:fixed;inset:0;width:100vw;height:100dvh;z-index:2147483647;background:#0b141a;overflow:hidden;font-family:Arial,sans-serif;">
            <video id="hidCamVideo_{stage_key_id}" autoplay playsinline muted style="display:none;"></video>
            <canvas id="waUnifiedCanvas_{stage_key_id}" tabindex="0" style="width:100%;height:100%;display:block;touch-action:none;cursor:grab;background:#0b141a;outline:none;"></canvas>

            <input type="text" id="kbTrigger_{stage_key_id}" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" style="position:fixed;top:0;left:0;width:2px;height:2px;opacity:0.01;border:none;padding:0;margin:0;background:transparent;color:transparent;caret-color:transparent;" />

            <div style="position:fixed;top:12px;left:12px;z-index:2147483647;display:flex;gap:5px;background:rgba(15,23,30,0.85);padding:5px 8px;border-radius:999px;border:1px solid rgba(255,255,255,0.28);">
                <button type="button" id="modePhotoBtn_{stage_key_id}" style="padding:5px 10px;border-radius:999px;border:none;background:#00a884;color:#fff;font-size:12px;font-weight:800;cursor:pointer;">📷 Photo</button>
                <button type="button" id="modeVideoBtn_{stage_key_id}" style="padding:5px 10px;border-radius:999px;border:none;background:#202c33;color:#e9edef;font-size:12px;font-weight:700;cursor:pointer;">🎥 Video</button>
                <button type="button" id="modeAudioBtn_{stage_key_id}" style="padding:5px 10px;border-radius:999px;border:none;background:#202c33;color:#e9edef;font-size:12px;font-weight:700;cursor:pointer;">🎙️ Audio</button>
            </div>

            <div style="position:fixed;top:62px;left:12px;z-index:2147483647;display:flex;gap:4px;flex-wrap:wrap;background:rgba(15,23,30,0.82);padding:4px 6px;border-radius:12px;border:1px solid rgba(255,255,255,0.22);">
                <button type="button" id="flipCamBtn_{stage_key_id}" title="Flip Front / Back Camera" style="padding:4px 9px;border-radius:8px;border:1px solid #64b5f6;background:#1f4e78;color:#fff;font-size:11px;font-weight:800;cursor:pointer;">🔄 Flip</button>
                <button type="button" data-zoom="0.5" class="g-zoom-btn" style="padding:4px 7px;border-radius:8px;border:1px solid #374852;background:#202c33;color:#e9edef;font-size:11px;font-weight:700;cursor:pointer;">0.5x</button>
                <button type="button" data-zoom="1.0" class="g-zoom-btn" style="padding:4px 7px;border-radius:8px;border:1px solid #00a884;background:#00a884;color:#fff;font-size:11px;font-weight:800;cursor:pointer;">1x</button>
                <button type="button" data-zoom="1.5" class="g-zoom-btn" style="padding:4px 7px;border-radius:8px;border:1px solid #374852;background:#202c33;color:#e9edef;font-size:11px;font-weight:700;cursor:pointer;">1.5x</button>
                <button type="button" data-zoom="2.5" class="g-zoom-btn" style="padding:4px 7px;border-radius:8px;border:1px solid #374852;background:#202c33;color:#e9edef;font-size:11px;font-weight:700;cursor:pointer;">2.5x</button>
                <button type="button" data-zoom="3.5" class="g-zoom-btn" style="padding:4px 7px;border-radius:8px;border:1px solid #374852;background:#202c33;color:#e9edef;font-size:11px;font-weight:700;cursor:pointer;">3.5x</button>
            </div>

            <button type="button" id="snapBtn_{stage_key_id}" style="display:none;position:fixed;bottom:calc(env(safe-area-inset-bottom, 0px) + 64px);left:50%;transform:translateX(-50%);z-index:2147483647;padding:12px 28px;border-radius:999px;border:2px solid #ffffff;background:#00a884;color:#ffffff;font-size:15px;font-weight:800;cursor:pointer;box-shadow:0 6px 18px rgba(0,0,0,0.6);">Snap Photo</button>

            <div id="vidCtrlBar_{stage_key_id}" style="display:none;position:fixed;bottom:calc(env(safe-area-inset-bottom, 0px) + 56px);left:50%;transform:translateX(-50%);z-index:2147483647;background:rgba(17,27,33,0.95);padding:10px 14px;border-radius:14px;border:1px solid #374852;color:#fff;text-align:center;min-width:260px;">
                <div style="display:flex;gap:8px;justify-content:center;">
                    <button type="button" id="vidRecBtn_{stage_key_id}" style="padding:8px 16px;border-radius:999px;border:none;background:#c62828;color:#fff;font-size:13px;font-weight:800;cursor:pointer;">● Rec Video</button>
                    <button type="button" id="vidStopBtn_{stage_key_id}" disabled style="padding:8px 16px;border-radius:999px;border:none;background:#455a64;color:#fff;font-size:13px;font-weight:800;cursor:pointer;">■ Stop & Save</button>
                </div>
                <div id="vidInfo_{stage_key_id}" style="margin-top:6px;font-size:11px;color:#cfd8dc;">Ready for video</div>
            </div>

            <div id="audCtrlBar_{stage_key_id}" style="display:none;position:fixed;bottom:calc(env(safe-area-inset-bottom, 0px) + 56px);left:50%;transform:translateX(-50%);z-index:2147483647;background:rgba(17,27,33,0.95);padding:12px 16px;border-radius:14px;border:1px solid #374852;color:#fff;text-align:center;min-width:270px;">
                <div style="display:flex;gap:8px;justify-content:center;">
                    <button type="button" id="audRecBtn_{stage_key_id}" style="padding:8px 16px;border-radius:999px;border:none;background:#c62828;color:#fff;font-size:13px;font-weight:800;cursor:pointer;">🎙️ Rec Audio</button>
                    <button type="button" id="audStopBtn_{stage_key_id}" disabled style="padding:8px 16px;border-radius:999px;border:none;background:#455a64;color:#fff;font-size:13px;font-weight:800;cursor:pointer;">■ Stop & Save</button>
                </div>
                <div id="audInfo_{stage_key_id}" style="margin-top:6px;font-size:11px;color:#cfd8dc;">Ready for voice note</div>
            </div>

            <button type="button" id="gearBtn_{stage_key_id}" title="Edit Settings" style="position:fixed;top:12px;right:14px;z-index:2147483647;width:44px;height:44px;border-radius:999px;border:2px solid rgba(255,255,255,0.85);background:rgba(15,23,30,0.85);color:#fff;font-size:21px;font-weight:800;display:flex;align-items:center;justify-content:center;cursor:pointer;box-shadow:0 4px 12px rgba(0,0,0,0.5);">⚙️</button>

            <div id="menuPanel_{stage_key_id}" style="display:none;position:fixed;top:64px;right:14px;z-index:2147483647;width:250px;max-width:86vw;background:rgba(17,27,33,0.96);border:1px solid #2a3942;border-radius:12px;padding:10px;color:#e9edef;box-shadow:0 10px 26px rgba(0,0,0,0.55);font-family:Arial,sans-serif;">
                <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;margin-bottom:8px;">
                    <button type="button" data-tool="text" class="g-tool-btn" style="padding:7px 4px;border-radius:8px;border:1px solid #00a884;background:#00a884;color:#fff;font-size:12px;font-weight:700;cursor:pointer;">Aa Text</button>
                    <button type="button" data-tool="pen" class="g-tool-btn" style="padding:7px 4px;border-radius:8px;border:1px solid #374852;background:#202c33;color:#e9edef;font-size:12px;font-weight:700;cursor:pointer;">✏️ Pen</button>
                    <button type="button" data-tool="eraser" class="g-tool-btn" style="padding:7px 4px;border-radius:8px;border:1px solid #374852;background:#202c33;color:#e9edef;font-size:12px;font-weight:700;cursor:pointer;">🧽 Erase</button>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:8px;">
                    <button type="button" data-tool="remover" class="g-tool-btn" style="padding:7px 4px;border-radius:8px;border:1px solid #374852;background:#202c33;color:#e9edef;font-size:12px;font-weight:700;cursor:pointer;">🪄 Remove</button>
                    <button type="button" id="undoBtn_{stage_key_id}" style="padding:7px 4px;border-radius:8px;border:1px solid #374852;background:#202c33;color:#e9edef;font-size:12px;font-weight:700;cursor:pointer;">↩️ Undo</button>
                </div>
                <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;font-size:12px;">
                    <label style="display:flex;align-items:center;gap:5px;cursor:pointer;">Text <input type="color" id="txtCol_{stage_key_id}" value="#D32F2F" style="width:28px;height:24px;border:none;background:none;padding:0;"></label>
                    <label style="display:flex;align-items:center;gap:5px;cursor:pointer;">Box/Pen <input type="color" id="boxCol_{stage_key_id}" value="#FFE047" style="width:28px;height:24px;border:none;background:none;padding:0;"></label>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:8px;">
                    <select id="bgMode_{stage_key_id}" style="padding:5px;border-radius:6px;background:#202c33;color:#e9edef;border:1px solid #374852;font-size:11px;">
                        <option value="solid" selected>BG: Solid</option>
                        <option value="semi">BG: Semi</option>
                        <option value="outline">BG: Border</option>
                        <option value="none">BG: None</option>
                    </select>
                    <select id="fontFmt_{stage_key_id}" style="padding:5px;border-radius:6px;background:#202c33;color:#e9edef;border:1px solid #374852;font-size:11px;">
                        <option value="bold" selected>Bold</option>
                        <option value="italic">Italic</option>
                        <option value="bold_italic">Bold Italic</option>
                        <option value="underline">Underline</option>
                    </select>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;">
                    <button type="button" id="clearBtn_{stage_key_id}" style="padding:6px;border-radius:7px;border:1px solid #536471;background:#111b21;color:#e9edef;font-size:11px;font-weight:700;cursor:pointer;">Clear All</button>
                    <button type="button" id="savePhotoBtn_{stage_key_id}" style="padding:6px;border-radius:7px;border:none;background:#00a884;color:#fff;font-size:11px;font-weight:800;cursor:pointer;">Save Photo</button>
                </div>
            </div>
        </div>
        <script>
        (function() {{
            const rootEl = document.getElementById("fullStageRoot_{stage_key_id}");
            const canvas = document.getElementById("waUnifiedCanvas_{stage_key_id}");
            const vidEl = document.getElementById("hidCamVideo_{stage_key_id}");
            const snapBtn = document.getElementById("snapBtn_{stage_key_id}");
            const kbTrigger = document.getElementById("kbTrigger_{stage_key_id}");
            if (!rootEl || !canvas || !vidEl || !kbTrigger) return;
            const ctx = canvas.getContext("2d");
            const workCanvas = document.createElement("canvas");
            const workCtx = workCanvas.getContext("2d");

            const modePhotoBtn = document.getElementById("modePhotoBtn_{stage_key_id}");
            const modeVideoBtn = document.getElementById("modeVideoBtn_{stage_key_id}");
            const modeAudioBtn = document.getElementById("modeAudioBtn_{stage_key_id}");
            const flipCamBtn = document.getElementById("flipCamBtn_{stage_key_id}");
            const zoomBtns = Array.from(rootEl.querySelectorAll(".g-zoom-btn"));

            const vidCtrlBar = document.getElementById("vidCtrlBar_{stage_key_id}");
            const vidRecBtn = document.getElementById("vidRecBtn_{stage_key_id}");
            const vidStopBtn = document.getElementById("vidStopBtn_{stage_key_id}");
            const vidInfo = document.getElementById("vidInfo_{stage_key_id}");

            const audCtrlBar = document.getElementById("audCtrlBar_{stage_key_id}");
            const audRecBtn = document.getElementById("audRecBtn_{stage_key_id}");
            const audStopBtn = document.getElementById("audStopBtn_{stage_key_id}");
            const audInfo = document.getElementById("audInfo_{stage_key_id}");

            const gearBtn = document.getElementById("gearBtn_{stage_key_id}");
            const menuPanel = document.getElementById("menuPanel_{stage_key_id}");
            const undoBtn = document.getElementById("undoBtn_{stage_key_id}");
            const clearBtn = document.getElementById("clearBtn_{stage_key_id}");
            const savePhotoBtn = document.getElementById("savePhotoBtn_{stage_key_id}");
            const txtColEl = document.getElementById("txtCol_{stage_key_id}");
            const boxColEl = document.getElementById("boxCol_{stage_key_id}");
            const bgModeEl = document.getElementById("bgMode_{stage_key_id}");
            const fontFmtEl = document.getElementById("fontFmt_{stage_key_id}");
            const toolBtns = Array.from(menuPanel.querySelectorAll(".g-tool-btn"));

            const initB64 = {js_init_b64};
            const autoStartCam = {js_auto_cam};
            const initMode = {js_init_mode};
            const stateKey = "ganpati_wa_unified_v46_{order_no}_{sub_no}_{stage_key_id}";

            const parentWin = window.parent || window;
            const parentDoc = parentWin.document || document;
            let parentStageHost = null;

            function lockParentFullScreen() {{
                try {{
                    if (window.frameElement) {{
                        const fe = window.frameElement;
                        fe.style.position = "fixed";
                        fe.style.inset = "0";
                        fe.style.width = "100vw";
                        fe.style.height = "100dvh";
                        fe.style.minHeight = "100dvh";
                        fe.style.maxHeight = "100dvh";
                        fe.style.zIndex = "2147483647";
                        fe.style.border = "none";
                        fe.style.borderRadius = "0";
                        fe.style.background = "#0b141a";
                        parentStageHost = fe;
                    }}
                    if (parentDoc && parentDoc.body) {{
                        parentDoc.body.style.overflow = "hidden";
                    }}
                    const remPad = parentDoc ? parentDoc.getElementById("ganpati-remote-pad") : null;
                    const remRest = parentDoc ? parentDoc.getElementById("ganpati-remote-restore") : null;
                    if (remPad) remPad.style.display = "none";
                    if (remRest) remRest.style.display = "none";
                }} catch (e) {{}}
            }}

            function unlockParentNormalView() {{
                try {{
                    if (parentStageHost) {{
                        parentStageHost.style.position = "";
                        parentStageHost.style.inset = "";
                        parentStageHost.style.width = "";
                        parentStageHost.style.height = "";
                        parentStageHost.style.minHeight = "";
                        parentStageHost.style.maxHeight = "";
                        parentStageHost.style.zIndex = "";
                        parentStageHost.style.border = "";
                        parentStageHost.style.borderRadius = "";
                        parentStageHost.style.background = "";
                    }}
                    if (parentDoc && parentDoc.body) {{
                        parentDoc.body.style.overflow = "";
                    }}
                    const remPad = parentDoc ? parentDoc.getElementById("ganpati-remote-pad") : null;
                    if (remPad) remPad.style.display = "block";
                }} catch (e) {{}}
            }}

            lockParentFullScreen();

            function pushMediaBlobToOrderDb(blob, mediaKind) {{
                const reader = new FileReader();
                reader.onloadend = function() {{
                    const resStr = String(reader.result || "");
                    const b64Part = resStr.split(",")[1] || "";
                    stopLiveCamStream();
                    stopAudioStream();
                    try {{ kbTrigger.blur(); }} catch (err) {{}}
                    unlockParentNormalView();
                    rootEl.style.display = "none";
                    if (b64Part && parentWin) {{
                        try {{
                            const u = new URL(parentWin.location.href);
                            u.searchParams.set("direct_save_media_b64", b64Part);
                            u.searchParams.set("direct_save_media_kind", mediaKind);
                            parentWin.location.href = u.toString();
                        }} catch (err) {{}}
                    }}
                }};
                reader.readAsDataURL(blob);
            }}

            let facingModeCur = "environment";
            let zoomFactor = 1.0;
            let mediaStream = null;
            let liveCamLoopId = null;
            let isLiveCamMode = false;
            let activeMediaMode = "photo";
            let vidRecorder = null;
            let vidChunks = [];
            let audStream = null;
            let audRecorder = null;
            let audChunks = [];

            function loadSnapshot() {{
                try {{
                    const raw = sessionStorage.getItem(stateKey);
                    if (raw) {{
                        const p = JSON.parse(raw);
                        if (p && Array.isArray(p.texts) && Array.isArray(p.strokes)) {{
                            return {{
                                texts: p.texts,
                                strokes: p.strokes,
                                heals: Array.isArray(p.heals) ? p.heals : []
                            }};
                        }}
                    }}
                }} catch (e) {{}}
                return {{ texts: [], strokes: [], heals: [] }};
            }}

            const initSnap = loadSnapshot();
            let textItems = initSnap.texts;
            let strokes = initSnap.strokes;
            let healPatches = initSnap.heals;
            let undoStack = [JSON.stringify({{ texts: textItems, strokes: strokes, heals: healPatches }})];

            let drawTool = "text";
            let activeColor = txtColEl.value || "#D32F2F";
            let activeBoxColor = boxColEl.value || "#FFE047";
            let bgMode = bgModeEl.value || "solid";
            let textFormat = fontFmtEl.value || "bold";

            let selectedTextIdx = textItems.length > 0 ? textItems.length - 1 : -1;
            let showAlignGuideNow = false;
            let cursorVisible = true;
            let dragOp = null;
            let dragMovedEnough = false;
            let currentStroke = null;
            let pointerStart = null;
            let pinchStartDist = 0;
            let pinchStartScale = 1.0;
            let pinchStartAngle = 0.0;
            let pinchStartRad = 0.0;

            let singleImg = null;
            let imgLoaded = false;

            function syncZoomButtons() {{
                zoomBtns.forEach(btn => {{
                    const zv = parseFloat(btn.getAttribute("data-zoom") || "1.0");
                    const on = Math.abs(zv - zoomFactor) < 0.01;
                    btn.style.background = on ? "#00a884" : "#202c33";
                    btn.style.borderColor = on ? "#00a884" : "#374852";
                    btn.style.color = on ? "#ffffff" : "#e9edef";
                }});
            }}

            zoomBtns.forEach(btn => {{
                btn.addEventListener("click", function(e) {{
                    e.preventDefault();
                    e.stopPropagation();
                    const zv = parseFloat(btn.getAttribute("data-zoom") || "1.0");
                    if (!isNaN(zv) && zv > 0) {{
                        zoomFactor = zv;
                        syncZoomButtons();
                        if (!isLiveCamMode && activeMediaMode === "photo") {{
                            renderScene();
                        }}
                    }}
                }});
            }});

            function openMobileKeyboardQuietly() {{
                const canType = (!isLiveCamMode && activeMediaMode === "photo" && drawTool === "text" && selectedTextIdx >= 0 && !!textItems[selectedTextIdx]);
                if (!canType) return;
                const savedWinX = window.scrollX;
                const savedWinY = window.scrollY;
                const savedParentX = parentWin ? parentWin.scrollX : 0;
                const savedParentY = parentWin ? parentWin.scrollY : 0;
                kbTrigger.value = " ";
                try {{
                    kbTrigger.focus({{ preventScroll: true }});
                    kbTrigger.setSelectionRange(1, 1);
                }} catch (e) {{
                    try {{ kbTrigger.focus(); }} catch (err) {{}}
                }}
                window.scrollTo(savedWinX, savedWinY);
                if (parentWin && typeof parentWin.scrollTo === "function") {{
                    parentWin.scrollTo(savedParentX, savedParentY);
                }}
            }}

            function appendCharToSticker(ch) {{
                if (isLiveCamMode || activeMediaMode !== "photo" || drawTool !== "text") return;
                if (selectedTextIdx < 0 || !textItems[selectedTextIdx]) return;
                const tgt = textItems[selectedTextIdx];
                tgt.text = String(tgt.text || "") + ch;
                tgt.color = activeColor;
                tgt.boxColor = activeBoxColor;
                tgt.bgMode = bgMode;
                tgt.textFormat = textFormat;
                cursorVisible = true;
                saveStateAndPushUndo();
                renderScene();
            }}

            function backspaceSticker() {{
                if (isLiveCamMode || activeMediaMode !== "photo" || drawTool !== "text") return;
                if (selectedTextIdx < 0 || !textItems[selectedTextIdx]) return;
                const tgt = textItems[selectedTextIdx];
                const curStr = String(tgt.text || "");
                if (curStr.length > 0) {{
                    tgt.text = curStr.slice(0, -1);
                    cursorVisible = true;
                    saveStateAndPushUndo();
                    renderScene();
                }}
            }}

            kbTrigger.addEventListener("beforeinput", function(e) {{
                if (e.inputType === "deleteContentBackward" || e.inputType === "deleteContentForward") {{
                    e.preventDefault();
                    backspaceSticker();
                    kbTrigger.value = " ";
                    return;
                }}
                if (e.inputType === "insertLineBreak" || e.inputType === "insertParagraph") {{
                    e.preventDefault();
                    appendCharToSticker("\\n");
                    kbTrigger.value = " ";
                    return;
                }}
                if (typeof e.data === "string" && e.data.length > 0) {{
                    e.preventDefault();
                    appendCharToSticker(e.data);
                    kbTrigger.value = " ";
                }}
            }});

            kbTrigger.addEventListener("keydown", function(e) {{
                if (e.key === "Backspace" || e.key === "Delete") {{
                    e.preventDefault();
                    e.stopPropagation();
                    backspaceSticker();
                    kbTrigger.value = " ";
                    return;
                }}
                if (e.key === "Enter") {{
                    e.preventDefault();
                    e.stopPropagation();
                    appendCharToSticker("\\n");
                    kbTrigger.value = " ";
                    return;
                }}
                if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {{
                    e.preventDefault();
                    e.stopPropagation();
                    appendCharToSticker(e.key);
                    kbTrigger.value = " ";
                }}
            }});

            kbTrigger.addEventListener("input", function() {{
                const raw = String(kbTrigger.value || "");
                const cleaned = raw.replace(/^ /, "");
                if (cleaned.length > 0) {{
                    appendCharToSticker(cleaned);
                }}
                kbTrigger.value = " ";
            }});

            function setModeTabStyle(mode) {{
                activeMediaMode = mode;
                const tabs = [
                    {{ el: modePhotoBtn, key: "photo" }},
                    {{ el: modeVideoBtn, key: "video" }},
                    {{ el: modeAudioBtn, key: "audio" }}
                ];
                tabs.forEach(t => {{
                    if (!t.el) return;
                    const on = t.key === mode;
                    t.el.style.background = on ? "#00a884" : "#202c33";
                    t.el.style.color = on ? "#ffffff" : "#e9edef";
                    t.el.style.fontWeight = on ? "800" : "700";
                }});
                if (vidCtrlBar) vidCtrlBar.style.display = (mode === "video") ? "block" : "none";
                if (audCtrlBar) audCtrlBar.style.display = (mode === "audio") ? "block" : "none";
                if (snapBtn) snapBtn.style.display = (mode === "photo" && isLiveCamMode) ? "block" : "none";
            }}

            function stopLiveCamStream() {{
                isLiveCamMode = false;
                if (snapBtn) snapBtn.style.display = "none";
                if (liveCamLoopId) {{
                    cancelAnimationFrame(liveCamLoopId);
                    liveCamLoopId = null;
                }}
                if (vidRecorder && vidRecorder.state !== "inactive") {{
                    try {{ vidRecorder.stop(); }} catch (e) {{}}
                }}
                if (mediaStream) {{
                    mediaStream.getTracks().forEach(t => t.stop());
                    mediaStream = null;
                }}
            }}

            function stopAudioStream() {{
                if (audRecorder && audRecorder.state !== "inactive") {{
                    try {{ audRecorder.stop(); }} catch (e) {{}}
                }}
                if (audStream) {{
                    audStream.getTracks().forEach(t => t.stop());
                    audStream = null;
                }}
            }}

            function drawZoomedSourceFrame(srcVideoOrImg, outW, outH, zVal) {{
                const effZ = Math.max(0.5, zVal || 1.0);
                if (effZ >= 1.0) {{
                    const cropW = outW / effZ;
                    const cropH = outH / effZ;
                    const sx = (outW - cropW) / 2.0;
                    const sy = (outH - cropH) / 2.0;
                    ctx.drawImage(srcVideoOrImg, sx, sy, cropW, cropH, 0, 0, outW, outH);
                }} else {{
                    const drawW = outW * effZ;
                    const drawH = outH * effZ;
                    const dx = (outW - drawW) / 2.0;
                    const dy = (outH - drawH) / 2.0;
                    ctx.fillStyle = "#0b141a";
                    ctx.fillRect(0, 0, outW, outH);
                    ctx.drawImage(srcVideoOrImg, dx, dy, drawW, drawH);
                }}
            }}

            function drawLiveCamFrame() {{
                if (!isLiveCamMode) return;
                if (vidEl.readyState >= 2 && vidEl.videoWidth > 0 && vidEl.videoHeight > 0) {{
                    canvas.width = vidEl.videoWidth;
                    canvas.height = vidEl.videoHeight;
                    drawZoomedSourceFrame(vidEl, canvas.width, canvas.height, zoomFactor);
                }}
                liveCamLoopId = requestAnimationFrame(drawLiveCamFrame);
            }}

            async function startUnifiedLiveCam(withAudioTrack) {{
                stopLiveCamStream();
                isLiveCamMode = true;
                if (snapBtn) snapBtn.style.display = (activeMediaMode === "photo") ? "block" : "none";
                canvas.width = 960;
                canvas.height = 640;
                ctx.fillStyle = "#0b141a";
                ctx.fillRect(0, 0, canvas.width, canvas.height);
                ctx.fillStyle = "#e9edef";
                ctx.font = "bold 20px Arial, sans-serif";
                ctx.textAlign = "center";
                ctx.fillText("Camera starting...", canvas.width / 2, canvas.height / 2);

                try {{
                    mediaStream = await navigator.mediaDevices.getUserMedia({{
                        video: {{ facingMode: facingModeCur }},
                        audio: !!withAudioTrack
                    }});
                    vidEl.srcObject = mediaStream;
                    await vidEl.play();
                    drawLiveCamFrame();
                }} catch (err) {{
                    isLiveCamMode = false;
                    if (snapBtn) snapBtn.style.display = "none";
                    ctx.fillStyle = "#0b141a";
                    ctx.fillRect(0, 0, canvas.width, canvas.height);
                    ctx.fillStyle = "#ff6b6b";
                    ctx.font = "bold 18px Arial, sans-serif";
                    ctx.fillText("Camera error: " + err.message, canvas.width / 2, canvas.height / 2);
                }}
            }}

            function activateAudioRecorderMode() {{
                stopLiveCamStream();
                setModeTabStyle("audio");
                canvas.width = 960;
                canvas.height = 640;
                ctx.fillStyle = "#0b141a";
                ctx.fillRect(0, 0, canvas.width, canvas.height);
                ctx.fillStyle = "#e9edef";
                ctx.font = "bold 22px Arial, sans-serif";
                ctx.textAlign = "center";
                ctx.fillText("Voice / Audio Recorder", canvas.width / 2, canvas.height / 2 - 20);
            }}

            if (flipCamBtn) {{
                flipCamBtn.addEventListener("click", function(e) {{
                    e.preventDefault();
                    e.stopPropagation();
                    facingModeCur = (facingModeCur === "environment") ? "user" : "environment";
                    if (activeMediaMode === "video") {{
                        startUnifiedLiveCam(true);
                    }} else {{
                        setModeTabStyle("photo");
                        startUnifiedLiveCam(false);
                    }}
                }});
            }}

            if (modePhotoBtn) {{
                modePhotoBtn.addEventListener("click", function(e) {{
                    e.preventDefault();
                    e.stopPropagation();
                    stopAudioStream();
                    setModeTabStyle("photo");
                    if (!imgLoaded) {{
                        startUnifiedLiveCam(false);
                    }} else {{
                        renderScene();
                    }}
                }});
            }}

            if (modeVideoBtn) {{
                modeVideoBtn.addEventListener("click", function(e) {{
                    e.preventDefault();
                    e.stopPropagation();
                    stopAudioStream();
                    setModeTabStyle("video");
                    startUnifiedLiveCam(true);
                }});
            }}

            if (modeAudioBtn) {{
                modeAudioBtn.addEventListener("click", function(e) {{
                    e.preventDefault();
                    e.stopPropagation();
                    activateAudioRecorderMode();
                }});
            }}

            if (vidRecBtn) {{
                vidRecBtn.addEventListener("click", function(e) {{
                    e.preventDefault();
                    e.stopPropagation();
                    if (!mediaStream) return;
                    vidChunks = [];
                    const opts = MediaRecorder.isTypeSupported("video/webm;codecs=vp8,opus") ? {{ mimeType: "video/webm;codecs=vp8,opus" }} : {{}};
                    vidRecorder = new MediaRecorder(mediaStream, opts);
                    vidRecorder.ondataavailable = ev => {{ if (ev.data && ev.data.size > 0) vidChunks.push(ev.data); }};
                    vidRecorder.onstop = () => {{
                        const blob = new Blob(vidChunks, {{ type: "video/webm" }});
                        if (vidInfo) vidInfo.innerText = "Saving video to order database...";
                        pushMediaBlobToOrderDb(blob, "video");
                    }};
                    vidRecorder.start();
                    vidRecBtn.disabled = true;
                    if (vidStopBtn) vidStopBtn.disabled = false;
                    if (vidInfo) vidInfo.innerText = "Recording live video...";
                }});
            }}

            if (vidStopBtn) {{
                vidStopBtn.addEventListener("click", function(e) {{
                    e.preventDefault();
                    e.stopPropagation();
                    if (vidRecorder && vidRecorder.state !== "inactive") vidRecorder.stop();
                    if (vidRecBtn) vidRecBtn.disabled = false;
                    vidStopBtn.disabled = true;
                }});
            }}

            if (audRecBtn) {{
                audRecBtn.addEventListener("click", async function(e) {{
                    e.preventDefault();
                    e.stopPropagation();
                    try {{
                        stopAudioStream();
                        audStream = await navigator.mediaDevices.getUserMedia({{ audio: true, video: false }});
                        audChunks = [];
                        audRecorder = new MediaRecorder(audStream);
                        audRecorder.ondataavailable = ev => {{ if (ev.data && ev.data.size > 0) audChunks.push(ev.data); }};
                        audRecorder.onstop = () => {{
                            const blob = new Blob(audChunks, {{ type: "audio/webm" }});
                            if (audInfo) audInfo.innerText = "Saving voice note to order database...";
                            pushMediaBlobToOrderDb(blob, "audio");
                        }};
                        audRecorder.start();
                        audRecBtn.disabled = true;
                        if (audStopBtn) audStopBtn.disabled = false;
                        if (audInfo) audInfo.innerText = "Recording voice note...";
                    }} catch (err) {{
                        if (audInfo) audInfo.innerText = "Mic error: " + err.message;
                    }}
                }});
            }}

            if (audStopBtn) {{
                audStopBtn.addEventListener("click", function(e) {{
                    e.preventDefault();
                    e.stopPropagation();
                    if (audRecorder && audRecorder.state !== "inactive") audRecorder.stop();
                    if (audStream) {{
                        audStream.getTracks().forEach(t => t.stop());
                        audStream = null;
                    }}
                    if (audRecBtn) audRecBtn.disabled = false;
                    audStopBtn.disabled = true;
                }});
            }}

            if (snapBtn) {{
                snapBtn.addEventListener("click", function(e) {{
                    e.preventDefault();
                    e.stopPropagation();
                    if (!isLiveCamMode || vidEl.videoWidth === 0) return;
                    const snapCanvas = document.createElement("canvas");
                    snapCanvas.width = vidEl.videoWidth;
                    snapCanvas.height = vidEl.videoHeight;
                    const sCtx = snapCanvas.getContext("2d");
                    const effZ = Math.max(0.5, zoomFactor || 1.0);
                    if (effZ >= 1.0) {{
                        const cropW = snapCanvas.width / effZ;
                        const cropH = snapCanvas.height / effZ;
                        sCtx.drawImage(vidEl, (snapCanvas.width - cropW) / 2.0, (snapCanvas.height - cropH) / 2.0, cropW, cropH, 0, 0, snapCanvas.width, snapCanvas.height);
                    }} else {{
                        const drawW = snapCanvas.width * effZ;
                        const drawH = snapCanvas.height * effZ;
                        sCtx.fillStyle = "#0b141a";
                        sCtx.fillRect(0, 0, snapCanvas.width, snapCanvas.height);
                        sCtx.drawImage(vidEl, (snapCanvas.width - drawW) / 2.0, (snapCanvas.height - drawH) / 2.0, drawW, drawH);
                    }}
                    const dataUrl = snapCanvas.toDataURL("image/jpeg", 0.9);
                    stopLiveCamStream();
                    zoomFactor = 1.0;
                    syncZoomButtons();
                    singleImg = new Image();
                    singleImg.onload = () => {{
                        imgLoaded = true;
                        textItems = [];
                        strokes = [];
                        healPatches = [];
                        selectedTextIdx = -1;
                        saveStateAndPushUndo();
                        renderScene();
                    }};
                    singleImg.src = dataUrl;
                }});
            }}

            function updateCursorStyle() {{
                canvas.style.cursor = (drawTool === "pen" || drawTool === "eraser" || drawTool === "remover") ? "crosshair" : "grab";
            }}

            function syncToolButtons() {{
                toolBtns.forEach(btn => {{
                    const active = btn.getAttribute("data-tool") === drawTool;
                    btn.style.background = active ? "#00a884" : "#202c33";
                    btn.style.borderColor = active ? "#00a884" : "#374852";
                    btn.style.color = active ? "#ffffff" : "#e9edef";
                }});
                updateCursorStyle();
            }}

            function saveStateAndPushUndo() {{
                const snapStr = JSON.stringify({{ texts: textItems, strokes: strokes, heals: healPatches }});
                try {{ sessionStorage.setItem(stateKey, snapStr); }} catch (e) {{}}
                if (undoStack[undoStack.length - 1] !== snapStr) {{
                    undoStack.push(snapStr);
                    if (undoStack.length > 50) undoStack.shift();
                }}
            }}

            function applySnapString(sStr) {{
                const obj = JSON.parse(sStr);
                textItems = Array.isArray(obj.texts) ? obj.texts : [];
                strokes = Array.isArray(obj.strokes) ? obj.strokes : [];
                healPatches = Array.isArray(obj.heals) ? obj.heals : [];
                selectedTextIdx = textItems.length > 0 ? textItems.length - 1 : -1;
                showAlignGuideNow = false;
                try {{ sessionStorage.setItem(stateKey, sStr); }} catch (e) {{}}
                renderScene();
            }}

            function spawnTextSticker() {{
                const yOff = Math.min(72.0, 32.0 + textItems.length * 10.0);
                textItems.push({{
                    text: "",
                    x: 50.0,
                    y: yOff,
                    wPct: 44.0,
                    scale: 1.0,
                    angle: 0.0,
                    color: activeColor,
                    boxColor: activeBoxColor,
                    bgMode: bgMode,
                    textFormat: textFormat
                }});
                selectedTextIdx = textItems.length - 1;
                showAlignGuideNow = false;
                cursorVisible = true;
                saveStateAndPushUndo();
                renderScene();
                openMobileKeyboardQuietly();
            }}

            function applySelectedStyle() {{
                if (selectedTextIdx >= 0 && textItems[selectedTextIdx]) {{
                    const tgt = textItems[selectedTextIdx];
                    tgt.color = activeColor;
                    tgt.boxColor = activeBoxColor;
                    tgt.bgMode = bgMode;
                    tgt.textFormat = textFormat;
                    saveStateAndPushUndo();
                    renderScene();
                }}
            }}

            gearBtn.addEventListener("click", function(e) {{
                e.preventDefault();
                e.stopPropagation();
                menuPanel.style.display = (menuPanel.style.display === "none") ? "block" : "none";
            }});

            function exportCleanCanvasDataUrl() {{
                const prevIdx = selectedTextIdx;
                const prevVis = cursorVisible;
                const prevGuide = showAlignGuideNow;
                selectedTextIdx = -1;
                cursorVisible = false;
                showAlignGuideNow = false;
                renderScene();
                const outUrl = canvas.toDataURL("image/jpeg", 0.9);
                selectedTextIdx = prevIdx;
                cursorVisible = prevVis;
                showAlignGuideNow = prevGuide;
                renderScene();
                return outUrl;
            }}

            if (savePhotoBtn) {{
                savePhotoBtn.addEventListener("click", function(e) {{
                    e.preventDefault();
                    e.stopPropagation();
                    stopLiveCamStream();
                    stopAudioStream();
                    try {{ kbTrigger.blur(); }} catch (err) {{}}
                    const dataUrl = exportCleanCanvasDataUrl();
                    const b64Part = dataUrl.split(",")[1] || "";
                    unlockParentNormalView();
                    rootEl.style.display = "none";
                    if (b64Part && parentWin) {{
                        try {{
                            const u = new URL(parentWin.location.href);
                            u.searchParams.set("direct_save_pic_b64", b64Part);
                            u.searchParams.set("direct_save_pic_slot", "{cur_slot}");
                            parentWin.location.href = u.toString();
                        }} catch (err) {{}}
                    }}
                }});
            }}

            toolBtns.forEach(btn => {{
                btn.addEventListener("click", function(e) {{
                    e.preventDefault();
                    e.stopPropagation();
                    stopLiveCamStream();
                    stopAudioStream();
                    setModeTabStyle("photo");
                    const nextTool = btn.getAttribute("data-tool");
                    drawTool = nextTool;
                    syncToolButtons();
                    if (nextTool === "text") {{
                        menuPanel.style.display = "none";
                        spawnTextSticker();
                    }}
                }});
            }});

            undoBtn.addEventListener("click", function(e) {{
                e.preventDefault();
                e.stopPropagation();
                stopLiveCamStream();
                stopAudioStream();
                setModeTabStyle("photo");
                if (undoStack.length > 1) {{
                    undoStack.pop();
                    applySnapString(undoStack[undoStack.length - 1]);
                }}
            }});

            clearBtn.addEventListener("click", function(e) {{
                e.preventDefault();
                e.stopPropagation();
                stopLiveCamStream();
                stopAudioStream();
                setModeTabStyle("photo");
                textItems = [];
                strokes = [];
                healPatches = [];
                selectedTextIdx = -1;
                showAlignGuideNow = false;
                saveStateAndPushUndo();
                renderScene();
            }});

            txtColEl.addEventListener("input", function() {{
                activeColor = txtColEl.value;
                applySelectedStyle();
            }});
            boxColEl.addEventListener("input", function() {{
                activeBoxColor = boxColEl.value;
                applySelectedStyle();
            }});
            bgModeEl.addEventListener("change", function() {{
                bgMode = bgModeEl.value;
                applySelectedStyle();
            }});
            fontFmtEl.addEventListener("change", function() {{
                textFormat = fontFmtEl.value;
                applySelectedStyle();
            }});

            function buildFontStr(fSize, fFmt) {{
                const isItalic = (fFmt === "italic" || fFmt === "bold_italic");
                const isBold = (fFmt === "bold" || fFmt === "bold_italic" || fFmt === "underline");
                return `${{isItalic ? "italic " : ""}}${{isBold ? "bold " : ""}}${{fSize}}px Arial, Helvetica, sans-serif`;
            }}

            function getAutoRemoverRadius(w, h) {{
                return Math.max(12, Math.round(Math.min(w, h) * 0.026));
            }}

            function sampleSurroundingPatch(srcCtx, px, py, rad) {{
                const w = workCanvas.width;
                const h = workCanvas.height;
                const sampleRadius = Math.max(rad * 2.2, 24);
                const candidates = [
                    {{ sx: px - sampleRadius, sy: py }},
                    {{ sx: px + sampleRadius, sy: py }},
                    {{ sx: px, sy: py - sampleRadius }},
                    {{ sx: px, sy: py + sampleRadius }},
                    {{ sx: px - sampleRadius * 0.8, sy: py - sampleRadius * 0.8 }},
                    {{ sx: px + sampleRadius * 0.8, sy: py + sampleRadius * 0.8 }}
                ];
                let best = null;
                let bestScore = Infinity;
                for (const c of candidates) {{
                    const cx = Math.max(rad + 2, Math.min(w - rad - 2, c.sx));
                    const cy = Math.max(rad + 2, Math.min(h - rad - 2, c.sy));
                    const x0 = Math.max(0, Math.floor(cx - rad));
                    const y0 = Math.max(0, Math.floor(cy - rad));
                    const pw = Math.min(w - x0, Math.ceil(rad * 2));
                    const ph = Math.min(h - y0, Math.ceil(rad * 2));
                    if (pw < 4 || ph < 4) continue;
                    const data = srcCtx.getImageData(x0, y0, pw, ph).data;
                    let sum = 0, sumSq = 0, count = 0;
                    for (let i = 0; i < data.length; i += 16) {{
                        const lum = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
                        sum += lum;
                        sumSq += lum * lum;
                        count += 1;
                    }}
                    const mean = sum / Math.max(1, count);
                    const variance = Math.max(0, sumSq / Math.max(1, count) - mean * mean);
                    if (variance < bestScore) {{
                        bestScore = variance;
                        best = {{ x0, y0, pw, ph }};
                    }}
                }}
                return best;
            }}

            function applyObjectRemoverAt(nx, ny) {{
                if (!imgLoaded) return;
                const w = workCanvas.width;
                const h = workCanvas.height;
                const px = nx * w;
                const py = ny * h;
                const rad = getAutoRemoverRadius(w, h);
                workCtx.clearRect(0, 0, w, h);
                workCtx.drawImage(singleImg, 0, 0, w, h);
                for (const hp of healPatches) {{
                    workCtx.save();
                    workCtx.beginPath();
                    workCtx.arc(hp.x * w, hp.y * h, hp.r * Math.min(w, h), 0, Math.PI * 2);
                    workCtx.clip();
                    workCtx.drawImage(
                        workCanvas,
                        hp.sx * w, hp.sy * h, hp.sw * w, hp.sh * h,
                        (hp.x - hp.r) * w, (hp.y - hp.r) * h, hp.r * 2 * w, hp.r * 2 * h
                    );
                    workCtx.restore();
                }}
                const patch = sampleSurroundingPatch(workCtx, px, py, rad);
                if (!patch) return;
                healPatches.push({{
                    x: nx, y: ny,
                    r: rad / Math.min(w, h),
                    sx: patch.x0 / w, sy: patch.y0 / h,
                    sw: patch.pw / w, sh: patch.ph / h
                }});
            }}

            function wrapLinesToWidth(ctx2d, text, maxWidthPx, fSize, fFmt) {{
                const paragraphs = String(text ?? "").split("\\n");
                const lines = [];
                ctx2d.font = buildFontStr(fSize, fFmt);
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
                const baseFont = Math.max(20, Math.round(Math.min(canvas.width, canvas.height) * 0.048));
                const fontSize = Math.max(14, Math.round(baseFont * (it.scale || 1.0)));
                const fFmt = it.textFormat || textFormat;
                ctx.save();
                ctx.font = buildFontStr(fontSize, fFmt);
                const minBoxW = Math.max(130, fontSize * 4.0);
                const maxBoxW = canvas.width * 0.88;
                const desiredW = Math.max(minBoxW, Math.min(maxBoxW, ((it.wPct || 44.0) / 100.0) * canvas.width));
                const displayText = String(it.text || "");
                const rawLines = wrapLinesToWidth(ctx, displayText, Math.max(50, desiredW - fontSize * 1.4), fontSize, fFmt);
                let widestLine = 0;
                for (const ln of rawLines) {{
                    widestLine = Math.max(widestLine, ctx.measureText(ln).width);
                }}
                const boxW = Math.max(minBoxW, Math.min(maxBoxW, Math.max(desiredW * 0.6, widestLine + fontSize * 1.8)));
                const lineH = Math.round(fontSize * 1.25);
                const padV = Math.max(9, Math.round(fontSize * 0.36));
                const boxH = Math.max(Math.round(fontSize * 1.75), rawLines.length * lineH + padV * 2);
                ctx.restore();

                const cx = ((it.x || 50.0) / 100.0) * canvas.width;
                const cy = ((it.y || 50.0) / 100.0) * canvas.height;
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
                    cx, cy, boxW, boxH, fontSize, lineH, rawLines, angleRad, fFmt,
                    leftHandle: {{ x: lx, y: ly }},
                    rightHandle: {{ x: rx, y: ry }},
                    delHandle: {{ x: delX, y: delY }}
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

                ctx.font = buildFontStr(lay.fontSize, lay.fFmt);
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
                        ctx.lineWidth = Math.max(2.5, Math.round(lay.fontSize * 0.09));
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

            function renderScene() {{
                if (isLiveCamMode || activeMediaMode !== "photo") return;
                if (!imgLoaded || !singleImg || !singleImg.complete || singleImg.naturalWidth === 0) return;
                canvas.width = singleImg.naturalWidth;
                canvas.height = singleImg.naturalHeight;
                workCanvas.width = singleImg.naturalWidth;
                workCanvas.height = singleImg.naturalHeight;

                ctx.clearRect(0, 0, canvas.width, canvas.height);
                drawZoomedSourceFrame(singleImg, canvas.width, canvas.height, zoomFactor);

                for (const hp of healPatches) {{
                    ctx.save();
                    ctx.beginPath();
                    ctx.arc(hp.x * canvas.width, hp.y * canvas.height, hp.r * Math.min(canvas.width, canvas.height), 0, Math.PI * 2);
                    ctx.clip();
                    ctx.drawImage(
                        canvas,
                        hp.sx * canvas.width, hp.sy * canvas.height, hp.sw * canvas.width, hp.sh * canvas.height,
                        (hp.x - hp.r) * canvas.width, (hp.y - hp.r) * canvas.height, hp.r * 2 * canvas.width, hp.r * 2 * canvas.height
                    );
                    ctx.restore();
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

            if (initMode === "video") {{
                setModeTabStyle("video");
                startUnifiedLiveCam(true);
            }} else if (initMode === "audio") {{
                activateAudioRecorderMode();
            }} else if (autoStartCam) {{
                setModeTabStyle("photo");
                startUnifiedLiveCam(false);
            }} else if (initB64) {{
                setModeTabStyle("photo");
                singleImg = new Image();
                singleImg.onload = () => {{
                    imgLoaded = true;
                    renderScene();
                }};
                singleImg.src = "data:image/jpeg;base64," + initB64;
            }}

            setInterval(() => {{
                if (!isLiveCamMode && activeMediaMode === "photo" && drawTool === "text" && selectedTextIdx >= 0 && textItems[selectedTextIdx]) {{
                    cursorVisible = !cursorVisible;
                    renderScene();
                }}
            }}, 550);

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
                healPatches = healPatches.filter(hp => Math.hypot(hp.x - nx, hp.y - ny) > Math.max(0.03, hp.r));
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

            function handlePointerDown(clientX, clientY) {{
                if (isLiveCamMode || activeMediaMode !== "photo") return;
                cursorVisible = true;
                pointerStart = {{ x: clientX, y: clientY }};
                dragMovedEnough = false;
                const pt = toCanvasPt(clientX, clientY);

                if (drawTool === "pen") {{
                    dragOp = "pen";
                    dragMovedEnough = true;
                    showAlignGuideNow = false;
                    currentStroke = {{ color: activeBoxColor || "#FF2E2E", pts: [{{ x: pt.nx, y: pt.ny }}] }};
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
                if (drawTool === "remover") {{
                    dragOp = "remover";
                    dragMovedEnough = true;
                    showAlignGuideNow = false;
                    applyObjectRemoverAt(pt.nx, pt.ny);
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
                            saveStateAndPushUndo();
                            renderScene();
                            return;
                        }}
                        dragOp = part + "_txt:" + i;
                        renderScene();
                        if (drawTool === "text") openMobileKeyboardQuietly();
                        return;
                    }}
                }}

                selectedTextIdx = -1;
                showAlignGuideNow = false;
                renderScene();
            }}

            function handlePointerMove(clientX, clientY) {{
                if (isLiveCamMode || activeMediaMode !== "photo" || !dragOp) return;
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
                }} else if (dragOp === "remover") {{
                    applyObjectRemoverAt(pt.nx, pt.ny);
                    renderScene();
                }} else if (dragOp.includes("_txt:")) {{
                    const [part, idxS] = dragOp.split("_txt:");
                    const idxN = parseInt(idxS, 10);
                    if (textItems[idxN]) {{
                        applyStickerGesture(textItems[idxN], part, pt);
                        renderScene();
                    }}
                }}
            }}

            function handlePointerUp() {{
                if (isLiveCamMode || activeMediaMode !== "photo" || !dragOp) return;
                if (dragMovedEnough && (dragOp === "pen" || dragOp === "eraser" || dragOp === "remover" || dragOp.includes("_txt:"))) {{
                    saveStateAndPushUndo();
                }}
                dragOp = null;
                dragMovedEnough = false;
                showAlignGuideNow = false;
                currentStroke = null;
                pointerStart = null;
                renderScene();
            }}

            canvas.addEventListener("mousedown", function(e) {{ handlePointerDown(e.clientX, e.clientY); }});
            canvas.addEventListener("mousemove", function(e) {{ handlePointerMove(e.clientX, e.clientY); }});
            window.addEventListener("mouseup", function() {{ handlePointerUp(); }});

            canvas.addEventListener("wheel", function(e) {{
                if (isLiveCamMode || activeMediaMode !== "photo") return;
                e.preventDefault();
                if (drawTool !== "text") return;
                const delta = e.deltaY < 0 ? 0.12 : -0.12;
                if (selectedTextIdx >= 0 && textItems[selectedTextIdx]) {{
                    textItems[selectedTextIdx].scale = Math.max(0.5, Math.min(3.2, +((textItems[selectedTextIdx].scale || 1.0) + delta).toFixed(2)));
                    saveStateAndPushUndo();
                    renderScene();
                }}
            }}, {{ passive: false }});

            canvas.addEventListener("touchstart", function(e) {{
                if (isLiveCamMode || activeMediaMode !== "photo") return;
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
                    }}
                }}
            }}, {{ passive: false }});

            canvas.addEventListener("touchmove", function(e) {{
                if (isLiveCamMode || activeMediaMode !== "photo") return;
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
                        renderScene();
                    }}
                }}
            }}, {{ passive: false }});

            canvas.addEventListener("touchend", function(e) {{
                if (isLiveCamMode || activeMediaMode !== "photo") return;
                if (e.touches.length === 0 && dragOp) {{
                    handlePointerUp();
                }}
            }}, {{ passive: false }});

            syncZoomButtons();
            syncToolButtons();
        }})();
        </script>
        """
        components.html(unified_canvas_html, height=760)

def persist_all_pictures():
    paths = []
    active_img_dir = get_active_img_dir()
    for slot_num in range(1, MAX_PICS + 1):
        raw_bytes = st.session_state.pic_bytes_store.get(slot_num)
        if raw_bytes is not None:
            img = Image.open(io.BytesIO(raw_bytes))
            save_path = os.path.join(active_img_dir, f"{order_no}_{sub_no}_slot{slot_num}.png")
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
