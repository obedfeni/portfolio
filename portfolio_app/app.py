import streamlit as st
import json
import io
from datetime import datetime
from pathlib import Path

# ─── PAGE CONFIG ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Professional Portfolio",
    page_icon="🗂️",
    layout="wide",
    initial_sidebar_state="collapsed",
    menu_items={"About": "Professional Document Portfolio"}
)

# ─── GOOGLE DRIVE ─────────────────────────────────────────────────────────────
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload, MediaIoBaseDownload
from google.oauth2.service_account import Credentials

SCOPES = ["https://www.googleapis.com/auth/drive"]

@st.cache_resource
def get_drive_service():
    creds = Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]), scopes=SCOPES)
    return build("drive", "v3", credentials=creds)

def get_folder_id():
    return st.secrets["google_drive"]["folder_id"]

def upload_to_drive(file_bytes, filename, mimetype):
    service = get_drive_service()
    meta = {"name": filename, "parents": [get_folder_id()]}
    media = MediaIoBaseUpload(io.BytesIO(file_bytes), mimetype=mimetype, resumable=True)
    return service.files().create(body=meta, media_body=media, fields="id").execute().get("id")

def download_from_drive(file_id):
    service = get_drive_service()
    buf = io.BytesIO()
    dl = MediaIoBaseDownload(buf, service.files().get_media(fileId=file_id))
    done = False
    while not done: _, done = dl.next_chunk()
    return buf.getvalue()

def delete_from_drive(file_id):
    get_drive_service().files().delete(fileId=file_id).execute()

def load_meta():
    service = get_drive_service()
    res = service.files().list(
        q=f"'{get_folder_id()}' in parents and name='_metadata.json' and trashed=false",
        fields="files(id)").execute()
    files = res.get("files", [])
    if not files:
        return {"profile": {}, "documents": []}
    return json.loads(download_from_drive(files[0]["id"]).decode("utf-8"))

def save_meta(data):
    service = get_drive_service()
    json_bytes = json.dumps(data, indent=2).encode("utf-8")

    res = service.files().list(
        q=f"'{get_folder_id()}' in parents and name='_metadata.json' and trashed=false",
        fields="files(id)"
    ).execute()

    files = res.get("files", [])

    media = MediaIoBaseUpload(
        io.BytesIO(json_bytes),
        mimetype="application/json",
        resumable=True
    )

    if files:
        # ✅ FIX: include body
        service.files().update(
            fileId=files[0]["id"],
            body={"name": "_metadata.json"},   # 👈 IMPORTANT
            media_body=media
        ).execute()
    else:
        service.files().create(
            body={"name": "_metadata.json", "parents": [get_folder_id()]},
            media_body=media
        ).execute()

# ─── HELPERS ──────────────────────────────────────────────────────────────────
def file_icon(filename):
    return {".pdf":"📄",".doc":"📝",".docx":"📝",".png":"🖼️",".jpg":"🖼️",
            ".jpeg":"🖼️",".xls":"📊",".xlsx":"📊",".csv":"📊",
            ".ppt":"📑",".pptx":"📑",".txt":"📃",".zip":"🗜️"
            }.get(Path(filename).suffix.lower(), "📎")

def human_size(b):
    b = int(b or 0)
    for u in ["B","KB","MB","GB"]:
        if b < 1024: return f"{b:.1f} {u}"
        b //= 1024
    return f"{b} GB"

MIME_MAP = {
    ".pdf":"application/pdf",".doc":"application/msword",
    ".docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",
    ".xls":"application/vnd.ms-excel",
    ".xlsx":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".ppt":"application/vnd.ms-powerpoint",
    ".pptx":"application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".txt":"text/plain",".csv":"text/csv",".zip":"application/zip",
}

# ─── SESSION STATE ────────────────────────────────────────────────────────────
if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False
if "show_admin_login" not in st.session_state:
    st.session_state.show_admin_login = False

# ─── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700;900&family=DM+Sans:wght@300;400;500;600&display=swap');
:root{--ink:#0d0d0d;--paper:#faf8f5;--gold:#c9a84c;--gold-lt:#e8d5a3;--steel:#2c3e50;--mist:#f0ede8;--border:#ddd8cf;--accent:#1a3a5c}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif;background:var(--paper);color:var(--ink)}

/* hide sidebar entirely for public view */
[data-testid="stSidebar"]{display:none}
[data-testid="collapsedControl"]{display:none}

/* admin sidebar when visible */
.admin-sidebar-open [data-testid="stSidebar"]{display:flex!important;background:var(--steel)!important;border-right:3px solid var(--gold)}
.admin-sidebar-open [data-testid="stSidebar"] *{color:#f0ede8!important}
.admin-sidebar-open [data-testid="collapsedControl"]{display:flex!important}

.hero{background:linear-gradient(135deg,var(--accent) 0%,var(--steel) 60%,#1a1a2e 100%);border-radius:16px;padding:48px 56px;margin-bottom:32px;position:relative;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,0.18)}
.hero::before{content:'';position:absolute;top:0;right:0;width:400px;height:400px;background:radial-gradient(circle,rgba(201,168,76,0.15) 0%,transparent 70%);border-radius:50%;transform:translate(30%,-30%)}
.hero-name{font-family:'Playfair Display',serif;font-size:3.2rem;font-weight:900;color:#fff;margin:0 0 6px 0}
.hero-title{font-size:1.1rem;color:var(--gold-lt);font-weight:300;letter-spacing:.12em;text-transform:uppercase;margin-bottom:16px}
.hero-bio{color:rgba(240,237,232,.8);font-size:1rem;line-height:1.7;max-width:600px}
.hero-divider{width:56px;height:3px;background:var(--gold);margin:18px 0;border-radius:2px}
.contact-chip{display:inline-flex;align-items:center;gap:6px;background:rgba(201,168,76,.12);border:1px solid var(--gold-lt);padding:6px 14px;border-radius:20px;font-size:.85rem;color:#e8d5a3;font-weight:500;margin:4px}

.stats-row{display:flex;gap:20px;margin-bottom:32px}
.stat-card{flex:1;background:#fff;border:1px solid var(--border);border-top:4px solid var(--gold);border-radius:10px;padding:20px 24px;text-align:center;box-shadow:0 4px 16px rgba(0,0,0,.05)}
.stat-number{font-family:'Playfair Display',serif;font-size:2.4rem;font-weight:700;color:var(--accent);line-height:1}
.stat-label{font-size:.78rem;color:#777;text-transform:uppercase;letter-spacing:.1em;margin-top:4px}

.section-heading{font-family:'Playfair Display',serif;font-size:1.6rem;font-weight:700;color:var(--accent);border-left:5px solid var(--gold);padding-left:16px;margin:32px 0 20px 0}

.doc-card{background:#fff;border:1px solid var(--border);border-radius:12px;padding:20px 22px;margin-bottom:14px;display:flex;align-items:center;gap:18px;box-shadow:0 2px 10px rgba(0,0,0,.04);transition:all .2s ease}
.doc-card:hover{border-color:var(--gold);box-shadow:0 8px 28px rgba(0,0,0,.10);transform:translateY(-2px)}
.doc-icon{font-size:2.2rem;flex-shrink:0}
.doc-info{flex:1;min-width:0}
.doc-name{font-weight:600;font-size:1rem;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.doc-type{display:inline-block;background:var(--mist);color:var(--accent);font-size:.72rem;font-weight:600;text-transform:uppercase;letter-spacing:.08em;padding:2px 10px;border-radius:20px;margin-top:4px;border:1px solid var(--border)}
.doc-meta{font-size:.78rem;color:#999;margin-top:3px}

.empty-state{text-align:center;padding:60px 20px;color:#aaa}
.empty-icon{font-size:4rem;margin-bottom:12px}

/* admin login modal style */
.login-box{max-width:380px;margin:80px auto;background:#fff;border-radius:16px;padding:40px;box-shadow:0 20px 60px rgba(0,0,0,0.12);border-top:4px solid var(--gold)}
.login-title{font-family:'Playfair Display',serif;font-size:1.6rem;font-weight:700;color:var(--accent);margin-bottom:6px}
.login-sub{font-size:.85rem;color:#999;margin-bottom:24px}

/* admin badge */
.admin-badge{display:inline-flex;align-items:center;gap:6px;background:var(--steel);color:var(--gold-lt)!important;padding:5px 14px;border-radius:20px;font-size:.78rem;font-weight:600;letter-spacing:.06em;margin-bottom:16px}

/* small admin link at footer */
.admin-link{text-align:right;padding:8px 0;font-size:.72rem;color:#ccc}
.admin-link a{color:#bbb;text-decoration:none;opacity:0.5}
.admin-link a:hover{opacity:1;color:var(--gold)}

.stButton>button{background:var(--accent)!important;color:white!important;border:none!important;border-radius:8px!important;font-weight:600!important;padding:10px 24px!important;transition:all .2s!important}
.stButton>button:hover{background:var(--gold)!important;color:var(--ink)!important}
.stTextInput>div>div>input,.stTextArea>div>div>textarea{border-color:var(--border)!important;border-radius:8px!important}
.main .block-container{padding-top:2rem;max-width:1100px}
#MainMenu,footer,header{visibility:hidden}
</style>
""", unsafe_allow_html=True)

# ─── LOAD DATA ────────────────────────────────────────────────────────────────
try:
    meta = load_meta()
except Exception as e:
    st.error(f"Could not connect to Google Drive: {e}")
    st.stop()

p    = meta.get("profile", {})
docs = meta.get("documents", [])

# ══════════════════════════════════════════════════════════════════════════════
#  PUBLIC PORTFOLIO VIEW  (what employers see)
# ══════════════════════════════════════════════════════════════════════════════
if not st.session_state.admin_logged_in and not st.session_state.show_admin_login:

    # Hero banner
    chips = "".join([
        f'<span class="contact-chip">✉️ {p["email"]}</span>'    if p.get("email")    else "",
        f'<span class="contact-chip">📞 {p["phone"]}</span>'    if p.get("phone")    else "",
        f'<span class="contact-chip">🔗 {p["linkedin"]}</span>' if p.get("linkedin") else "",
        f'<span class="contact-chip">🌐 {p["website"]}</span>'  if p.get("website")  else "",
    ])
    st.markdown(f"""
    <div class="hero">
        <div class="hero-name">{p.get('name','Your Name')}</div>
        <div class="hero-title">{p.get('title','Professional Title')}</div>
        <div class="hero-divider"></div>
        <div class="hero-bio">{p.get('bio','Welcome to my professional portfolio.')}</div>
        {"<br>"+chips if chips else ""}
    </div>""", unsafe_allow_html=True)

    # Stats
    cats = sorted(set(d["type"] for d in docs)) if docs else []
    total_sz = sum(int(d.get("size",0)) for d in docs)
    sz_str = f"{total_sz/1024:.0f} KB" if total_sz < 1024*1024 else f"{total_sz/1024/1024:.1f} MB"

    st.markdown(f"""
    <div class="stats-row">
      <div class="stat-card"><div class="stat-number">{len(docs)}</div><div class="stat-label">Documents</div></div>
      <div class="stat-card"><div class="stat-number">{len(cats)}</div><div class="stat-label">Categories</div></div>
      <div class="stat-card"><div class="stat-number">{sz_str if docs else "—"}</div><div class="stat-label">Total Size</div></div>
    </div>""", unsafe_allow_html=True)

    # Documents
    if docs:
        st.markdown('<div class="section-heading">📂 Documents</div>', unsafe_allow_html=True)

        c1, c2 = st.columns([1, 2])
        with c1:
            sel_cat = st.selectbox("Category", ["All"] + cats, label_visibility="collapsed")
        with c2:
            search = st.text_input("Search", placeholder="🔍 Search by name or category...", label_visibility="collapsed")

        filtered = [d for d in docs if sel_cat == "All" or d["type"] == sel_cat]
        if search:
            filtered = [d for d in filtered if search.lower() in d["display_name"].lower() or search.lower() in d["type"].lower()]

        if not filtered:
            st.markdown('<div class="empty-state"><div class="empty-icon">🔍</div><div>No documents match.</div></div>', unsafe_allow_html=True)
        else:
            for doc in filtered:
                ext  = Path(doc.get("original_filename","file")).suffix
                icon = file_icon(doc.get("original_filename","file.pdf"))
                c_card, c_btn = st.columns([5, 1])
                with c_card:
                    st.markdown(f"""
                    <div class="doc-card">
                      <div class="doc-icon">{icon}</div>
                      <div class="doc-info">
                        <div class="doc-name">{doc['display_name']}</div>
                        <span class="doc-type">{doc['type']}</span>
                        <div class="doc-meta">📅 {doc.get('uploaded_at','')[:10]} &nbsp;💾 {human_size(doc.get('size',0))}{' &nbsp;• '+doc['description'] if doc.get('description') else ''}</div>
                      </div>
                    </div>""", unsafe_allow_html=True)
                with c_btn:
                    st.markdown("<br>", unsafe_allow_html=True)
                    if st.button("⬇️ Download", key=f"dl_{doc['drive_id']}"):
                        with st.spinner("Preparing download..."):
                            file_bytes = download_from_drive(doc["drive_id"])
                            mime = MIME_MAP.get(ext.lower(), "application/octet-stream")
                            st.download_button(
                                "💾 Save File", data=file_bytes,
                                file_name=f"{doc['display_name']}{ext}", mime=mime,
                                key=f"save_{doc['drive_id']}"
                            )
    else:
        st.markdown('<div class="empty-state"><div class="empty-icon">📂</div><div>No documents have been uploaded yet.</div></div>', unsafe_allow_html=True)

    # Hidden admin link at the very bottom
    st.markdown("---")
    st.markdown('<div class="admin-link"><a href="?admin=1" target="_self">⚙</a></div>', unsafe_allow_html=True)

    # Detect admin link click via query params
    params = st.query_params
    if params.get("admin") == "1":
        st.session_state.show_admin_login = True
        st.query_params.clear()
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
#  ADMIN LOGIN
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.show_admin_login and not st.session_state.admin_logged_in:

    st.markdown("""
    <div class="login-box">
        <div class="login-title">🔐 Admin Access</div>
        <div class="login-sub">Enter your password to manage your portfolio</div>
    </div>
    """, unsafe_allow_html=True)

    col = st.columns([1, 2, 1])[1]
    with col:
        st.markdown("### 🔐 Admin Login")
        password = st.text_input("Password", type="password", placeholder="Enter admin password")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Login", use_container_width=True):
                correct = st.secrets.get("admin", {}).get("password", "admin1234")
                if password == correct:
                    st.session_state.admin_logged_in = True
                    st.session_state.show_admin_login = False
                    st.rerun()
                else:
                    st.error("Incorrect password.")
        with c2:
            if st.button("← Back", use_container_width=True):
                st.session_state.show_admin_login = False
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
#  ADMIN PANEL  (only you see this after login)
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.admin_logged_in:

    # Admin top bar
    col_title, col_logout = st.columns([5, 1])
    with col_title:
        st.markdown('<span class="admin-badge">🔒 ADMIN MODE</span>', unsafe_allow_html=True)
    with col_logout:
        if st.button("🚪 Logout"):
            st.session_state.admin_logged_in = False
            st.rerun()

    # Admin tabs
    tab1, tab2, tab3 = st.tabs(["⬆️  Upload Document", "👤  Edit Profile", "🗑️  Manage Documents"])

    # ── TAB 1: UPLOAD ────────────────────────────────────────────────────────
    with tab1:
        st.markdown('<div class="section-heading">⬆️ Upload a Document</div>', unsafe_allow_html=True)
        meta = load_meta()
        docs = meta.get("documents", [])

        c1, c2 = st.columns(2)
        with c1:
            uploaded = st.file_uploader("Choose file",
                type=["pdf","doc","docx","png","jpg","jpeg","xls","xlsx","ppt","pptx","txt","zip","csv"])
        with c2:
            disp_name = st.text_input("Document Name *", placeholder="e.g. AWS Cloud Certificate")
            existing_types = sorted(set(d["type"] for d in docs))
            presets = sorted(set([
                "CV / Resume","Certificate","Academic Transcript",
                "Cover Letter","Reference Letter","ID Document",
                "Portfolio","Project Report","Other"
            ] + existing_types))
            type_choice = st.selectbox("Category *", ["— Select or enter below —"] + presets)
            custom_type = st.text_input("Or enter a custom category", placeholder="e.g. Professional License")
            doc_type = custom_type.strip() if custom_type.strip() else type_choice
            desc = st.text_area("Description (optional)", placeholder="Brief note...", height=80)

        st.markdown("---")
        if st.button("☁️ Upload to Google Drive", use_container_width=True):
            if not uploaded:
                st.error("Please select a file.")
            elif not disp_name.strip():
                st.error("Please provide a document name.")
            elif doc_type in ["— Select or enter below —", ""]:
                st.error("Please select or enter a category.")
            else:
                with st.spinner("Uploading to Google Drive... ☁️"):
                    ext = Path(uploaded.name).suffix
                    mime = MIME_MAP.get(ext.lower(), "application/octet-stream")
                    file_bytes = uploaded.getvalue()
                    drive_id = upload_to_drive(
                        file_bytes,
                        f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uploaded.name}",
                        mime
                    )
                    meta["documents"].append({
                        "display_name": disp_name.strip(),
                        "original_filename": uploaded.name,
                        "drive_id": drive_id,
                        "type": doc_type,
                        "description": desc.strip(),
                        "size": len(file_bytes),
                        "uploaded_at": datetime.now().isoformat(),
                    })
                    save_meta(meta)
                st.success(f"✅ **{disp_name}** uploaded under **{doc_type}**!")
                st.balloons()

        st.markdown("---")
        st.markdown("### 📋 All Documents")
        for d in sorted(meta.get("documents",[]), key=lambda x: x.get("uploaded_at",""), reverse=True):
            st.markdown(f"☁️ **{d['display_name']}** &nbsp;|&nbsp; `{d['type']}` &nbsp;|&nbsp; {human_size(d.get('size',0))} &nbsp;|&nbsp; {d.get('uploaded_at','')[:10]}")

    # ── TAB 2: EDIT PROFILE ──────────────────────────────────────────────────
    with tab2:
        st.markdown('<div class="section-heading">👤 Edit Your Profile</div>', unsafe_allow_html=True)
        meta = load_meta()
        p = meta.get("profile", {})

        with st.form("profile_form"):
            c1, c2 = st.columns(2)
            with c1:
                name     = st.text_input("Full Name *",          value=p.get("name",""),     placeholder="Jane Doe")
                title    = st.text_input("Professional Title *", value=p.get("title",""),    placeholder="Software Engineer")
                email    = st.text_input("Email",                value=p.get("email",""),    placeholder="jane@example.com")
            with c2:
                phone    = st.text_input("Phone",                value=p.get("phone",""),    placeholder="+233 XX XXX XXXX")
                linkedin = st.text_input("LinkedIn",             value=p.get("linkedin",""), placeholder="linkedin.com/in/janedoe")
                website  = st.text_input("Website",              value=p.get("website",""),  placeholder="janedoe.com")
            bio = st.text_area("About Me", value=p.get("bio",""),
                               placeholder="Write a short professional bio...", height=110)

            if st.form_submit_button("💾 Save Profile", use_container_width=True):
                if not name or not title:
                    st.error("Name and Title are required.")
                else:
                    meta["profile"] = dict(name=name, title=title, bio=bio,
                                           email=email, phone=phone, linkedin=linkedin, website=website)
                    save_meta(meta)
                    st.success("✅ Profile saved! Employers will see your updated info immediately.")

    # ── TAB 3: MANAGE / DELETE ───────────────────────────────────────────────
    with tab3:
        st.markdown('<div class="section-heading">🗑️ Manage Documents</div>', unsafe_allow_html=True)
        meta = load_meta()
        docs = meta.get("documents", [])

        if not docs:
            st.info("No documents uploaded yet.")
        else:
            for i, doc in enumerate(docs):
                c_info, c_del = st.columns([5, 1])
                with c_info:
                    icon = file_icon(doc.get("original_filename","file"))
                    st.markdown(f"{icon} **{doc['display_name']}** &nbsp;|&nbsp; `{doc['type']}` &nbsp;|&nbsp; {human_size(doc.get('size',0))} &nbsp;|&nbsp; {doc.get('uploaded_at','')[:10]}")
                with c_del:
                    if st.button("🗑️ Delete", key=f"del_{i}"):
                        try:
                            delete_from_drive(doc["drive_id"])
                        except Exception:
                            pass
                        meta["documents"].pop(i)
                        save_meta(meta)
                        st.success(f"'{doc['display_name']}' deleted.")
                        st.rerun()
