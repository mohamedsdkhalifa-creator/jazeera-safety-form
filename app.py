
# -*- coding: utf-8 -*-
import os
import uuid
from datetime import date, datetime
import pandas as pd
import streamlit as st
from PIL import Image

# إعدادات عامة
st.set_page_config(page_title="ملاحظات السلامة لمصنع دهانات الجزيرة مصر", page_icon="🛡️", layout="wide")

DATA_DIR = "data"
UPLOADS_DIR = "uploads"
DATA_FILE = os.path.join(DATA_DIR, "safety_notes.csv")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)

COLUMNS = [
    "التاريخ",
    "الموقع",
    "القسم",
    "الوصف",
    "مستوى_الخطورة",
    "صورة",
    "اسم_المبلغ",
    "رقم_الاتصال"
]

@st.cache_data(show_spinner=False)
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_csv(DATA_FILE)
        except Exception:
            df = pd.DataFrame(columns=COLUMNS)
    else:
        df = pd.DataFrame(columns=COLUMNS)
    # تأكد من وجود كل الأعمدة
    for c in COLUMNS:
        if c not in df.columns:
            df[c] = ""
    return df

@st.cache_data(show_spinner=False)
def get_unique_values(series):
    return sorted([x for x in series.dropna().unique().tolist() if str(x).strip() != ""]) 


def save_data(row: dict, image_file):
    """حفظ البيانات في CSV وحفظ الصورة إن وُجدت."""
    # حفظ الصورة (اختياري)
    image_path = ""
    if image_file is not None:
        # توليد اسم فريد للصورة
        ext = os.path.splitext(image_file.name)[1].lower()
        if ext not in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
            ext = ".jpg"
        fname = f"img_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex}{ext}"
        image_path = os.path.join(UPLOADS_DIR, fname)
        with open(image_path, 'wb') as f:
            f.write(image_file.getbuffer())
    
    # تحميل البيانات الحالية (بدون كاش)
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
    else:
        df = pd.DataFrame(columns=COLUMNS)

    row_to_add = {
        "التاريخ": row.get("التاريخ"),
        "الموقع": row.get("الموقع", "").strip(),
        "القسم": row.get("القسم", "").strip(),
        "الوصف": row.get("الوصف", "").strip(),
        "مستوى_الخطورة": row.get("مستوى_الخطورة"),
        "صورة": image_path,
        "اسم_المبلغ": row.get("اسم_المبلغ", "").strip(),
        "رقم_الاتصال": row.get("رقم_الاتصال", "").strip(),
    }

    df = pd.concat([df, pd.DataFrame([row_to_add])], ignore_index=True)
    df.to_csv(DATA_FILE, index=False)

    # تحديث الكاش
    load_data.clear()


def search_filter(df: pd.DataFrame, keyword: str, depts: list, risks: list, date_range: tuple):
    if df.empty:
        return df

    out = df.copy()

    # تصفية بالتواريخ
    try:
        out["_dt"] = pd.to_datetime(out["التاريخ"], errors='coerce').dt.date
        if date_range and isinstance(date_range, (list, tuple)) and len(date_range) == 2 and all(date_range):
            start, end = date_range
            out = out[(out["_dt"] >= start) & (out["_dt"] <= end)]
        out = out.drop(columns=["_dt"])
    except Exception:
        pass

    # الأقسام
    if depts:
        out = out[out["القسم"].isin(depts)]

    # مستويات الخطورة
    if risks:
        out = out[out["مستوى_الخطورة"].isin(risks)]

    # الكلمة المفتاحية (بحث مبسط عبر أعمدة مختارة)
    if keyword:
        kw = str(keyword).strip().lower()
        mask = (
            out["الوصف"].fillna("").str.lower().str.contains(kw)
            | out["الموقع"].fillna("").str.lower().str.contains(kw)
            | out["اسم_المبلغ"].fillna("").str.lower().str.contains(kw)
        )
        out = out[mask]

    return out

# ---------------- واجهة التطبيق ----------------
PAGES = ["الصفحة التعريفية", "تسجيل ملاحظة سلامة", "عرض الملاحظات", "عن التطبيق"]
page = st.sidebar.radio("انتقل إلى:", PAGES, index=0)

st.sidebar.markdown("""
**ملاحظات:**
- هذا التطبيق للاستخدام الداخلي لتوثيق ملاحظات السلامة بالمصنع.
- البيانات تُحفظ داخل ملف CSV ضمن مجلد `data`، وقد تُفقد عند إعادة نشر التطبيق على السحابة.
""")

if page == "الصفحة التعريفية":
    st.title("🛡️ ملاحظات السلامة لمصنع دهانات الجزيرة مصر")
    st.markdown(
        """
        ### عن المصنع
        مصنع **دهانات الجزيرة مصر** من المصانع الرائدة في تصنيع الدهانات عالية الجودة، ويلتزم بتطبيق أعلى معايير **السلامة والصحة المهنية**.

        ### قسم السلامة والصحة المهنية
        الهدف هو ضمان بيئة عمل **آمنة وصحية** لجميع العاملين من خلال الإجراءات الوقائية، التفتيشات الدورية، وبرامج التدريب.

        **رئيس القسم:** م/محمد جمال  
        **قائد فريق السلامة:** محمد خليفة — 01156629742
        """
    )

elif page == "تسجيل ملاحظة سلامة":
    st.header("📝 تسجيل ملاحظة سلامة")
    with st.form("safety_form", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            d = st.date_input("التاريخ", value=date.today(), format="YYYY-MM-DD")
            location = st.text_input("الموقع / منطقة العمل", placeholder="مثال: خط الإنتاج 2")
        with col2:
            dept = st.selectbox("القسم", ["", "الإنتاج", "السلامة", "الجودة", "الصيانة", "المخازن", "الإدارة"])
            risk = st.selectbox("مستوى الخطورة", ["", "منخفض", "متوسط", "عالي"]) 
        with col3:
            reporter = st.text_input("اسم المُبلِّغ")
            phone = st.text_input("رقم الاتصال", placeholder="مثال: 0115xxxxxxx")
        desc = st.text_area("وصف الملاحظة", placeholder="أدخل وصفًا واضحًا للملاحظة والإجراء المقترح")
        image = st.file_uploader("إرفاق صورة (اختياري)", type=["png", "jpg", "jpeg", "gif", "webp"])

        submitted = st.form_submit_button("حفظ الملاحظة")
        if submitted:
            errors = []
            if not location.strip():
                errors.append("الرجاء إدخال الموقع")
            if not dept.strip():
                errors.append("الرجاء اختيار القسم")
            if not desc.strip():
                errors.append("الرجاء كتابة وصف الملاحظة")
            if not risk.strip():
                errors.append("الرجاء تحديد مستوى الخطورة")
            if not reporter.strip():
                errors.append("الرجاء إدخال اسم المُبلِّغ")

            if errors:
                for e in errors:
                    st.error(e)
            else:
                row = {
                    "التاريخ": d.strftime("%Y-%m-%d"),
                    "الموقع": location,
                    "القسم": dept,
                    "الوصف": desc,
                    "مستوى_الخطورة": risk,
                    "اسم_المبلغ": reporter,
                    "رقم_الاتصال": phone,
                }
                save_data(row, image)
                st.success("تم حفظ الملاحظة بنجاح ✅")
                st.balloons()

elif page == "عرض الملاحظات":
    st.header("📊 عرض الملاحظات والبحث والتصفية")
    df = load_data()

    if df.empty:
        st.info("لا توجد ملاحظات بعد. يُرجى إضافة ملاحظات من صفحة \"تسجيل ملاحظة سلامة\".")
    else:
        # تحويل عمود التاريخ
        _dates = pd.to_datetime(df["التاريخ"], errors='coerce').dt.date
        min_d = _dates.min()
        max_d = _dates.max()

        with st.expander("🔍 عوامل البحث والتصفية", expanded=True):
            c1, c2, c3 = st.columns([1.2, 1, 1])
            with c1:
                keyword = st.text_input("كلمة مفتاحية (الوصف/الموقع/الاسم)")
                date_range = st.date_input("نطاق التاريخ", value=(min_d, max_d) if (min_d and max_d) else None)
            with c2:
                depts = st.multiselect("القسم", options=get_unique_values(df["القسم"]))
            with c3:
                risks = st.multiselect("مستوى الخطورة", options=["منخفض", "متوسط", "عالي"])

        filtered = search_filter(df, keyword, depts, risks, date_range if isinstance(date_range, tuple) else None)

        st.caption(f"عدد السجلات: {len(filtered)} من {len(df)}")
        st.dataframe(filtered, use_container_width=True)

        # تنزيل البيانات
        csv = filtered.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            "⬇️ تنزيل النتائج CSV",
            data=csv,
            file_name=f"safety_notes_filtered_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
        )

        # عرض صور مختصرة إن وُجدت
        with st.expander("🖼️ عرض الصور المرفوعة"):
            imgs = filtered["صورة"].dropna().tolist()
            imgs = [p for p in imgs if isinstance(p, str) and p.strip() and os.path.exists(p)]
            if not imgs:
                st.write("لا توجد صور مرفوعة للنتائج الحالية.")
            else:
                ncols = 4
                rows = (len(imgs) + ncols - 1) // ncols
                for r in range(rows):
                    cols = st.columns(ncols)
                    for i in range(ncols):
                        idx = r*ncols + i
                        if idx < len(imgs):
                            try:
                                cols[i].image(imgs[idx], use_column_width=True)
                            except Exception:
                                pass

elif page == "عن التطبيق":
    st.header("ℹ️ عن التطبيق")
    st.markdown(
        """
        هذا التطبيق مخصص لتسجيل وعرض **ملاحظات السلامة** في مصنع دهانات الجزيرة مصر.

        **الميزات الأساسية:**
        - صفحة تعريفية بالمصنع وقسم السلامة.
        - نموذج **تسجيل الملاحظات** مع التحقق من الحقول المهمة.
        - صفحة **عرض الملاحظات** مع **بحث وتصفية** وتنزيل النتائج.

        **ملاحظات هامة عند النشر على السحابة:**
        - يُحفظ الملف `data/safety_notes.csv` ضمن مساحة تشغيل التطبيق، وقد يتم مسحه عند إعادة التشغيل أو إعادة النشر.
        - للاحتفاظ الدائم بالبيانات، يُفضّل ربط التطبيق بمخزن خارجي (Google Sheets, Airtable, قاعدة بيانات، إلخ).
        """
    )
