# ملاحظات السلامة لمصنع دهانات الجزيرة مصر (نسخة محسّنة)

تطبيق بسيط بـ **Streamlit** لتسجيل ومتابعة ملاحظات السلامة، مع بحث وتصفية وتصدير إلى Excel ولوحة مؤشرات.

## التشغيل محليًا

1) تثبيت المتطلبات:

```bash
pip install -r requirements.txt
```

2) تشغيل التطبيق:

```bash
streamlit run app.py
```

## المزايا الجديدة قبل النشر
- لوحة مؤشرات (رسوم بيانية وكروت مؤشرات أساسية).
- التقاط صور بالكاميرا من الجوال (Streamlit `camera_input`).
- حساب تلقائي لتاريخ الإغلاق المتوقع من مدة الأيام إن لم يحدد.
- تنبيه عند الملاحظات المتأخرة (حساب أيام حتى الاستحقاق).
- استيراد دفعة من Excel.
- خيار تخزين على Google Sheets عبر `st.secrets` (اختياري) مع سقوط تلقائي إلى CSV.

## تفعيل Google Sheets (اختياري)
1) أنشئ Service Account من Google Cloud وفعّل Google Sheets API.
2) شارك ملف Google Sheet مع بريد الخدمة.
3) في Streamlit Cloud استخدم Secrets بهذا الشكل:

```toml
[gsheets]
enabled = true
sheet_id = "YOUR_SHEET_ID"

[gcp_service_account]
# محتوى JSON كامل لحساب الخدمة (project_id, private_key, client_email, ...)
```

> **ملاحظة:** الصور تُخزن محليًا في مجلد `data/images/`. على استضافة مجانية قد تكون الذاكرة مؤقتة؛ للحفظ الدائم للصور يمكن الربط لاحقًا بـ Google Drive/SharePoint.
