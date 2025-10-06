# -*- coding: utf-8 -*-
# تطبيق "ملاحظات السلامة لمصنع دهانات الجزيرة مصر" (نسخة محسّنة قبل النشر)
# مطوّر باستخدام Streamlit

import streamlit as st
import pandas as pd
from io import BytesIO
from datetime import datetime, date
import os
import uuid
from PIL import Image, ImageOps
import plotly.express as px

# محاولات اختيارية لـ Google Sheets
try:
    import gspread
    from google.oauth2.service_account import Credentials
except Exception:
    gspread = None
    Credentials = None

APP_TITLE = "ملاحظات السلامة لمصنع دهانات الجزيرة مصر"
DATA_DIR = 'data'
IMG_DIR = os.path.join(DATA_DIR, 'images')
CSV_PATH = os.path.join(DATA_DIR, 'notes.csv')

# ---------- إعداد الواجهة (RTL + Wide) ----------
st.set_page_config(page_title=APP_TITLE, layout='wide')
st.markdown(
    """
    <style>
    html, body, [class*="css"]  { direction: rtl; text-align: right; }
    .rtl { direction: rtl; text-align: right; }
    .stMarkdown p, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 { direction: rtl; text-align: right; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- ثوابت القوائم المنسدلة ----------
RESPONSIBLE_OPTS = ['الصيانة', 'الإنتاج', 'المخازن', 'الجودة', 'البحث والتطوير', 'الدعم الفني', 'الإدارة العليا']
LOCATION_OPTS = ['عنبر المائية', 'عنبر الصناعية', 'مخزن الخامات', 'مخزن العبوات', 'مخزن المنتج التام']
RISK_OPTS = ['منخفض', 'متوسط', 'مرتفع']
STATUS_OPTS = ['مفتوحة', 'مغلقة']
OBSERVER_OPTS = ['حسام جمعه', 'علاء صفوت', 'محمود ياسين', 'محمد خليفه']

COLUMNS = [
    'المسلسل','تاريخ الملاحظة','وصف الملاحظة','الإجراء التصحيحي',
    'صورة قبل','صورة بعد','المسئول عن التنفيذ','مكان الملاحظة',
    'معدل الخطورة','حالة الملاحظة','تاريخ الإغلاق المتوقع',
    'تاريخ التنفيذ الفعلي','الوقت المتوقع للإغلاق (يوم)','اسم صاحب الملاحظة',
    'تاريخ الإدخال','آخر تحديث'
]

# ---------- تهيئة مجلدات وملفات البيانات ----------
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(IMG_DIR, exist_ok=True)
if not os.path.exists(CSV_PATH):
    df_init = pd.DataFrame(columns=COLUMNS)
    df_init.to_csv(CSV_PATH, index=False, encoding='utf-8-sig')

# ---------- دوال مساعدة (CSV افتراضيًا) ----------
def load_data():
    if os.path.exists(CSV_PATH):
        try:
            df = pd.read_csv(CSV_PATH, encoding='utf-8-sig')
        except Exception:
            df = pd.read_csv(CSV_PATH)
        for col in ['تاريخ الملاحظة','تاريخ الإغلاق المتوقع','تاريخ التنفيذ الفعلي','تاريخ الإدخال','آخر تحديث']:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce').dt.date
        for c in COLUMNS:
            if c not in df.columns:
                df[c] = None
        return df[COLUMNS]
    return pd.DataFrame(columns=COLUMNS)


def save_data(df: pd.DataFrame):
    df.to_csv(CSV_PATH, index=False, encoding='utf-8-sig')


def _save_image(file, prefix):
    if not file:
        return ''
    try:
        image = Image.open(file)
        try:
            image = ImageOps.exif_transpose(image)
        except Exception:
            pass
        ext = os.path.splitext(getattr(file, 'name', 'image.jpg'))[1].lower() or '.jpg'
        name = f"{prefix}_{uuid.uuid4().hex}{ext}"
        path = os.path.join(IMG_DIR, name)
        image.save(path)
        return path
    except Exception:
        ext = os.path.splitext(getattr(file, 'name', 'image.bin'))[1].lower() or '.bin'
        name = f"{prefix}_{uuid.uuid4().hex}{ext}"
        path = os.path.join(IMG_DIR, name)
        try:
            with open(path, 'wb') as f:
                f.write(file.getbuffer())
        except Exception:
            return ''
        return path


def next_serial(df: pd.DataFrame) -> int:
    if df.empty:
        return 1
    try:
        nums = pd.to_numeric(df['المسلسل'], errors='coerce')
        max_num = int(pd.Series(nums).max() or 0)
        return max_num + 1
    except Exception:
        return len(df) + 1


def filter_df(df: pd.DataFrame,
              date_from: date | None,
              date_to: date | None,
              responsibles: list,
              locations: list,
              risks: list,
              statuses: list,
              observers: list,
              keyword: str):
    filt = df.copy()
    if date_from:
        filt = filt[filt['تاريخ الملاحظة'] >= date_from]
    if date_to:
        filt = filt[filt['تاريخ الملاحظة'] <= date_to]
    if responsibles:
        filt = filt[filt['المسئول عن التنفيذ'].isin(responsibles)]
    if locations:
        filt = filt[filt['مكان الملاحظة'].isin(locations)]
    if risks:
        filt = filt[filt['معدل الخطورة'].isin(risks)]
    if statuses:
        filt = filt[filt['حالة الملاحظة'].isin(statuses)]
    if observers:
        filt = filt[filt['اسم صاحب الملاحظة'].isin(observers)]
    if keyword:
        kw = keyword.strip()
        if kw:
            mask = filt['وصف الملاحظة'].fillna('').str.contains(kw, case=False) | \
                   filt['الإجراء التصحيحي'].fillna('').str.contains(kw, case=False)
            filt = filt[mask]
    return filt


def download_excel(df: pd.DataFrame) -> BytesIO:
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='الملاحظات')
    output.seek(0)
    return output

# ---------- طبقة التخزين (CSV أو Google Sheets) ----------
class DataStore:
    def __init__(self):
        self.mode = 'csv'
        self.gc = None
        self.sh = None
        self.ws = None
        self.ws_name = 'notes'
        # إعداد Google Sheets من secrets إذا كان مفعلاً
        try:
            gs_cfg = st.secrets.get('gsheets', {})
            enabled = bool(gs_cfg.get('enabled', False))
            if enabled and gspread is not None and Credentials is not None:
                sa_info = st.secrets.get('gcp_service_account', None)
                sheet_id = gs_cfg.get('sheet_id')
                if sa_info and sheet_id:
                    creds = Credentials.from_service_account_info(sa_info, scopes=['https://www.googleapis.com/auth/spreadsheets'])
                    self.gc = gspread.authorize(creds)
                    self.sh = self.gc.open_by_key(sheet_id)
                    try:
                        self.ws = self.sh.worksheet(self.ws_name)
                    except Exception:
                        self.ws = self.sh.add_worksheet(title=self.ws_name, rows=2000, cols=40)
                        self.ws.append_row(COLUMNS)
                    self.mode = 'gsheets'
        except Exception as e:
            st.warning('تعذر تفعيل الربط بـ Google Sheets، سيتم الحفظ محليًا. سبب: ' + str(e))
            self.mode = 'csv'

    def load(self) -> pd.DataFrame:
        if self.mode == 'gsheets' and self.ws is not None:
            try:
                data = self.ws.get_all_records()
                df = pd.DataFrame(data)
                for c in COLUMNS:
                    if c not in df.columns:
                        df[c] = None
                df = df[COLUMNS]
                for col in ['تاريخ الملاحظة','تاريخ الإغلاق المتوقع','تاريخ التنفيذ الفعلي','تاريخ الإدخال','آخر تحديث']:
                    if col in df.columns:
                        df[col] = pd.to_datetime(df[col], errors='coerce').dt.date
                return df
            except Exception as e:
                st.error('فشل القراءة من Google Sheets، سيتم الاعتماد على النسخة المحلية. ' + str(e))
        return load_data()

    def save(self, df: pd.DataFrame):
        if self.mode == 'gsheets' and self.ws is not None:
            try:
                df2 = df.copy()
                for col in ['تاريخ الملاحظة','تاريخ الإغلاق المتوقع','تاريخ التنفيذ الفعلي','تاريخ الإدخال','آخر تحديث']:
                    if col in df2.columns:
                        df2[col] = df2[col].astype(str)
                self.ws.clear()
                self.ws.append_row(COLUMNS)
                rows = df2.astype(str).values.tolist()
                if rows:
                    # تقسيم الدُفع لتجنب حدود Google API
                    chunk = 300
                    for i in range(0, len(rows), chunk):
                        self.ws.append_rows(rows[i:i+chunk])
                return
            except Exception as e:
                st.error('فشل الحفظ إلى Google Sheets، سيتم الحفظ محليًا. ' + str(e))
        save_data(df)

store = DataStore()

# ---------- صفحات ----------

def render_home():
    st.title(APP_TITLE)
    st.markdown(
        """
        **قسم السلامة والصحة المهنية – مصنع دهانات الجزيرة مصر**  
        رئيس القسم: م/ محمد جمال  
        قائد فريق السلامة: محمد خليفه – 01156629742  
        
        يسهل هذا التطبيق تسجيل ملاحظات السلامة ومتابعتها حتى الإغلاق الفعلي، مع إمكانية البحث والتصفية والتصدير إلى Excel.
        """
    )


def render_dashboard():
    st.header('لوحة المؤشرات')
    df = store.load()
    if df.empty:
        st.info('لا توجد بيانات بعد.')
        return
    today = date.today()
    df['أيام منذ الملاحظة'] = (pd.to_datetime(today) - pd.to_datetime(df['تاريخ الملاحظة'])).dt.days
    if 'تاريخ الإغلاق المتوقع' in df.columns:
        due = pd.to_datetime(df['تاريخ الإغلاق المتوقع'], errors='coerce')
        df['أيام حتى الاستحقاق'] = (due - pd.to_datetime(today)).dt.days
    else:
        df['أيام حتى الاستحقاق'] = None

    c1, c2, c3, c4 = st.columns(4)
    total = len(df)
    open_cnt = int((df['حالة الملاحظة'] == 'مفتوحة').sum())
    closed_cnt = int((df['حالة الملاحظة'] == 'مغلقة').sum())
    overdue_cnt = int(((df['حالة الملاحظة'] == 'مفتوحة') & (pd.to_numeric(df['أيام حتى الاستحقاق'], errors='coerce') < 0)).sum())
    c1.metric('إجمالي الملاحظات', total)
    c2.metric('مفتوحة', open_cnt)
    c3.metric('مغلقة', closed_cnt)
    c4.metric('متأخرة', overdue_cnt)

    g1, g2 = st.columns(2)
    with g1:
        st.subheader('حسب معدل الخطورة')
        fig = px.pie(df, names='معدل الخطورة', title='توزيع الملاحظات حسب معدل الخطورة')
        st.plotly_chart(fig, use_container_width=True)
    with g2:
        st.subheader('حسب الحالة')
        fig = px.pie(df, names='حالة الملاحظة', title='توزيع الملاحظات حسب الحالة')
        st.plotly_chart(fig, use_container_width=True)

    g3, g4 = st.columns(2)
    with g3:
        st.subheader('حسب المسئول عن التنفيذ')
        grp = df.groupby('المسئول عن التنفيذ').size().reset_index(name='العدد')
        fig = px.bar(grp, x='المسئول عن التنفيذ', y='العدد', title='عدد الملاحظات لكل مسئول')
        st.plotly_chart(fig, use_container_width=True)
    with g4:
        st.subheader('متوسط مدة الإغلاق (أيام)')
        closed = df[df['حالة الملاحظة'] == 'مغلقة'].copy()
        if not closed.empty:
            closed['المدة'] = (pd.to_datetime(closed['تاريخ التنفيذ الفعلي']) - pd.to_datetime(closed['تاريخ الملاحظة'])).dt.days
            fig = px.box(closed, y='المدة', points='all', title='توزيع مدد الإغلاق')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info('لا توجد ملاحظات مغلقة لحساب المدة.')


def render_add_form():
    st.header('إضافة ملاحظة جديدة')
    df = store.load()

    with st.form('add_note_form', clear_on_submit=False):
        col1, col2, col3 = st.columns(3)
        default_serial = next_serial(df)
        serial = col1.number_input('المسلسل', min_value=1, step=1, value=default_serial)
        obs_date = col2.date_input('تاريخ الملاحظة', value=date.today())
        enable_expected = col3.checkbox('تحديد تاريخ الإغلاق المتوقع؟', value=False)
        expected_close = col3.date_input('تاريخ الإغلاق المتوقع', value=date.today()) if enable_expected else None

        desc = st.text_area('وصف الملاحظة')
        action = st.text_area('الإجراء التصحيحي')

        c4, c5, c6 = st.columns(3)
        responsible = c4.selectbox('المسئول عن التنفيذ', RESPONSIBLE_OPTS)
        location = c5.selectbox('مكان الملاحظة', LOCATION_OPTS)
        risk = c6.selectbox('معدل الخطورة', RISK_OPTS, index=1)

        c7, c8, c9 = st.columns(3)
        status = c7.selectbox('حالة الملاحظة', STATUS_OPTS, index=0)
        enable_actual = c8.checkbox('تحديد تاريخ التنفيذ الفعلي؟', value=False)
        actual_date = c8.date_input('تاريخ التنفيذ الفعلي', value=date.today()) if enable_actual else None
        expected_days = c9.number_input('الوقت المتوقع للإغلاق (يوم)', min_value=0, step=1, value=0)

        observer = st.selectbox('اسم صاحب الملاحظة', OBSERVER_OPTS)

        st.markdown('**إرفاق الصور**')
        use_camera = st.toggle('التقاط الصور من الكاميرا (للموبايل)?', value=False)
        c10, c11 = st.columns(2)
        if use_camera:
            before_img = c10.camera_input('صورة الملاحظة قبل')
            after_img = c11.camera_input('صورة الملاحظة بعد')
        else:
            before_img = c10.file_uploader('صورة الملاحظة قبل', type=['jpg','jpeg','png','webp','bmp','tiff'])
            after_img = c11.file_uploader('صورة الملاحظة بعد', type=['jpg','jpeg','png','webp','bmp','tiff'])

        submitted = st.form_submit_button('حفظ الملاحظة')

        if submitted:
            df = store.load()
            # التحقق من الإدخالات الأساسية
            errors = []
            if not str(desc).strip():
                errors.append('حقل "وصف الملاحظة" مطلوب.')
            if status == 'مغلقة' and not (actual_date):
                errors.append('عند اختيار الحالة "مغلقة" يجب تحديد تاريخ التنفيذ الفعلي.')
            if errors:
                for e in errors:
                    st.error(e)
                return
            # منع تكرار مسلسل موجود
            if str(serial) in df['المسلسل'].astype(str).values:
                st.error('رقم المسلسل موجود بالفعل. من فضلك اختر رقماً آخر.')
                return
            # حفظ الصور
            before_path = _save_image(before_img, 'before') if before_img else ''
            after_path = _save_image(after_img, 'after') if after_img else ''

            # حساب تاريخ الإغلاق المتوقع من مدة الأيام إن لم يحدد صراحة
            if expected_close is None and expected_days and expected_days > 0:
                from datetime import timedelta
                expected_close_calc = obs_date + timedelta(days=int(expected_days))
            else:
                expected_close_calc = expected_close

            now = date.today()
            row = {
                'المسلسل': int(serial),
                'تاريخ الملاحظة': obs_date,
                'وصف الملاحظة': desc,
                'الإجراء التصحيحي': action,
                'صورة قبل': before_path,
                'صورة بعد': after_path,
                'المسئول عن التنفيذ': responsible,
                'مكان الملاحظة': location,
                'معدل الخطورة': risk,
                'حالة الملاحظة': status,
                'تاريخ الإغلاق المتوقع': expected_close_calc,
                'تاريخ التنفيذ الفعلي': actual_date,
                'الوقت المتوقع للإغلاق (يوم)': int(expected_days),
                'اسم صاحب الملاحظة': observer,
                'تاريخ الإدخال': now,
                'آخر تحديث': now,
            }
            df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
            store.save(df)
            st.success('تم حفظ الملاحظة بنجاح ✅')


def render_list_search():
    st.header('عرض / بحث الملاحظات')
    df = store.load()

    # أعمدة اشتقاقية للمؤشرات
    if not df.empty:
        today = date.today()
        df['أيام منذ الملاحظة'] = (pd.to_datetime(today) - pd.to_datetime(df['تاريخ الملاحظة'])).dt.days
        df['متأخرة؟'] = False
        if 'تاريخ الإغلاق المتوقع' in df.columns:
            due = pd.to_datetime(df['تاريخ الإغلاق المتوقع'], errors='coerce')
            df['أيام حتى الاستحقاق'] = (due - pd.to_datetime(today)).dt.days
            df.loc[(df['حالة الملاحظة'] == 'مفتوحة') & (due.notna()) & (df['أيام حتى الاستحقاق'] < 0), 'متأخرة؟'] = True
        else:
            df['أيام حتى الاستحقاق'] = None

    with st.expander('فلاتر البحث', expanded=True):
        c1, c2, c3 = st.columns(3)
        min_date = df['تاريخ الملاحظة'].min() if not df.empty else None
        max_date = df['تاريخ الملاحظة'].max() if not df.empty else None
        date_from = c1.date_input('من تاريخ', value=min_date)
        date_to = c2.date_input('إلى تاريخ', value=max_date)
        keyword = c3.text_input('بحث بالكلمات (الوصف / الإجراء)')

        c4, c5, c6 = st.columns(3)
        responsibles = c4.multiselect('المسئول عن التنفيذ', RESPONSIBLE_OPTS)
        locations = c5.multiselect('مكان الملاحظة', LOCATION_OPTS)
        risks = c6.multiselect('معدل الخطورة', RISK_OPTS)

        c7, c8 = st.columns(2)
        statuses = c7.multiselect('حالة الملاحظة', STATUS_OPTS)
        observers = c8.multiselect('اسم صاحب الملاحظة', OBSERVER_OPTS)

        if st.button('إعادة تعيين الفلاتر'):
            st.session_state.clear()
            st.rerun()

    filt = filter_df(df, date_from, date_to, responsibles, locations, risks, statuses, observers, keyword)

    # مؤشرات سريعة + رسوم
    st.markdown('---')
    cA, cB, cC, cD = st.columns(4)
    total = len(filt)
    open_cnt = int((filt['حالة الملاحظة'] == 'مفتوحة').sum()) if not filt.empty else 0
    closed_cnt = int((filt['حالة الملاحظة'] == 'مغلقة').sum()) if not filt.empty else 0
    overdue_cnt = int((filt.get('متأخرة؟', pd.Series([]))).sum()) if not filt.empty else 0
    cA.metric('إجمالي الملاحظات', total)
    cB.metric('مفتوحة', open_cnt)
    cC.metric('مغلقة', closed_cnt)
    cD.metric('متأخرة', overdue_cnt)

    if not filt.empty:
        cc1, cc2 = st.columns(2)
        with cc1:
            fig1 = px.pie(filt, names='معدل الخطورة', title='توزيع الملاحظات حسب معدل الخطورة')
            st.plotly_chart(fig1, use_container_width=True)
        with cc2:
            fig2 = px.bar(filt.groupby('المسئول عن التنفيذ').size().reset_index(name='العدد'), x='المسئول عن التنفيذ', y='العدد', title='عدد الملاحظات حسب المسئول')
            st.plotly_chart(fig2, use_container_width=True)

    # ترتيب وجدول مختصر
    with st.container():
        csort1, csort2 = st.columns(2)
        sort_by = csort1.selectbox('ترتيب حسب', ['تاريخ الملاحظة','معدل الخطورة','حالة الملاحظة','المسلسل','أيام حتى الاستحقاق','أيام منذ الملاحظة'], index=0)
        ascending = csort2.checkbox('تصاعدي؟', value=True)
        if not filt.empty and sort_by in filt.columns:
            filt = filt.sort_values(by=sort_by, ascending=ascending)

    show_cols = ['المسلسل','تاريخ الملاحظة','اسم صاحب الملاحظة','مكان الملاحظة','المسئول عن التنفيذ','معدل الخطورة','حالة الملاحظة','أيام حتى الاستحقاق','متأخرة؟']
    intersect = [c for c in show_cols if c in filt.columns]
    st.dataframe(filt[intersect], use_container_width=True)

    # تفاصيل كل سجل
    st.markdown('---')
    st.subheader('تفاصيل السجلات')

    for _, row in filt.iterrows():
        with st.expander(f"ملاحظة رقم {row['المسلسل']} – {row['وصف الملاحظة'][:50] if isinstance(row['وصف الملاحظة'], str) else ''}"):
            c1, c2 = st.columns(2)
            with c1:
                st.write('**الوصف:**')
                st.write(row['وصف الملاحظة'])
                st.write('**الإجراء التصحيحي:**')
                st.write(row['الإجراء التصحيحي'])
                st.write('**تفاصيل:**')
                st.write(f"المسئول: {row['المسئول عن التنفيذ']} | المكان: {row['مكان الملاحظة']} | الخطورة: {row['معدل الخطورة']}")
                st.write(f"الحالة: {row['حالة الملاحظة']} | تاريخ الإغلاق المتوقع: {row['تاريخ الإغلاق المتوقع']} | تاريخ التنفيذ الفعلي: {row['تاريخ التنفيذ الفعلي']}")
                st.write(f"صاحب الملاحظة: {row['اسم صاحب الملاحظة']} | تاريخ الإدخال: {row['تاريخ الإدخال']} | آخر تحديث: {row['آخر تحديث']}")
                if 'أيام حتى الاستحقاق' in row and pd.notna(row['أيام حتى الاستحقاق']):
                    st.info(f"أيام حتى الاستحقاق: {int(row['أيام حتى الاستحقاق'])}")
            with c2:
                bpath = row['صورة قبل']
                apath = row['صورة بعد']
                if isinstance(bpath, str) and bpath and os.path.exists(bpath):
                    st.image(bpath, caption='صورة قبل', use_column_width=True)
                if isinstance(apath, str) and apath and os.path.exists(apath):
                    st.image(apath, caption='صورة بعد', use_column_width=True)

    # تنزيل البيانات
    st.markdown('---')
    excel_data = download_excel(filt if not filt.empty else df)
    st.download_button('تحميل البيانات كملف Excel', data=excel_data, file_name='safety_notes.xlsx', mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

    # استيراد بيانات من Excel
    st.markdown('---')
    st.subheader('استيراد من Excel لإضافة عدة ملاحظات')
    uploaded_xl = st.file_uploader('ارفع ملف Excel بنفس عناوين الأعمدة القياسية', type=['xlsx'])
    if uploaded_xl is not None:
        try:
            new_df = pd.read_excel(uploaded_xl)
            missing = [c for c in COLUMNS if c not in new_df.columns]
            if missing:
                st.error('الأعمدة التالية مفقودة: ' + ', '.join(missing))
            else:
                cur_df = store.load()
                duplicates = set(cur_df['المسلسل'].astype(str)).intersection(set(new_df['المسلسل'].astype(str)))
                if duplicates:
                    st.error('يوجد أرقام مسلسل مكررة بالفعل ولن يتم إدراجها: ' + ', '.join(map(str, list(duplicates)[:10])))
                new_df = new_df[~new_df['المسلسل'].astype(str).isin(duplicates)]
                merged = pd.concat([cur_df, new_df], ignore_index=True)
                store.save(merged)
                st.success(f'تم إدراج {len(new_df)} سجل/سجلات بنجاح.')
        except Exception as e:
            st.error('تعذر قراءة الملف: ' + str(e))

    # تعديل / إغلاق ملاحظة
    st.markdown('---')
    st.subheader('تحديث حالة ملاحظة')
    if df.empty:
        st.info('لا توجد سجلات للتحديث.')
        return

    selected_serial = st.selectbox('اختر رقم المسلسل للتحديث', options=df['المسلسل'].astype(str).tolist())
    if selected_serial:
        record = df[df['المسلسل'].astype(str) == selected_serial].iloc[0]
        new_status = st.selectbox('الحالة الجديدة', STATUS_OPTS, index=STATUS_OPTS.index(record['حالة الملاحظة']) if record['حالة الملاحظة'] in STATUS_OPTS else 0)
        has_actual = st.checkbox('تحديث/تحديد تاريخ التنفيذ الفعلي؟', value=bool(pd.notna(record['تاريخ التنفيذ الفعلي'])))
        new_actual_date = st.date_input('تاريخ التنفيذ الفعلي (إن وُجد)', value=record['تاريخ التنفيذ الفعلي'] if pd.notna(record['تاريخ التنفيذ الفعلي']) else date.today()) if has_actual else None
        new_after_img = st.file_uploader('تحديث صورة (بعد) اختيارية', type=['jpg','jpeg','png','webp','bmp','tiff'], key=f"after_{selected_serial}")
        if st.button('حفظ التحديث'):
            idx = df[df['المسلسل'].astype(str) == selected_serial].index[0]
            if new_status == 'مغلقة' and new_actual_date is None:
                st.error('عند إغلاق الملاحظة يجب تحديد تاريخ التنفيذ الفعلي.')
            else:
                df.at[idx, 'حالة الملاحظة'] = new_status
                df.at[idx, 'تاريخ التنفيذ الفعلي'] = new_actual_date
                if new_after_img is not None:
                    new_after_path = _save_image(new_after_img, 'after')
                    df.at[idx, 'صورة بعد'] = new_after_path
                df.at[idx, 'آخر تحديث'] = date.today()
                store.save(df)
                st.success('تم تحديث السجل بنجاح ✅')


def main():
    st.sidebar.title('القائمة')
    page = st.sidebar.radio('الانتقال إلى:', ['لوحة المؤشرات','صفحة تعريفية','إضافة ملاحظة','عرض / بحث الملاحظات'], index=0)
    st.sidebar.caption('وضع التخزين: ' + ('Google Sheets' if getattr(store, 'mode', 'csv')=='gsheets' else 'CSV محلي'))

    if page == 'لوحة المؤشرات':
        render_dashboard()
    elif page == 'صفحة تعريفية':
        render_home()
    elif page == 'إضافة ملاحظة':
        render_add_form()
    else:
        render_list_search()

if __name__ == '__main__':
    main()
