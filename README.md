
# ملاحظات السلامة لمصنع دهانات الجزيرة مصر

تطبيق **Streamlit** لتسجيل وعرض ملاحظات السلامة مع إمكانيات **البحث والتصفية**.

## المتطلبات
- Python 3.9+
- المكتبات: `streamlit`, `pandas`, `pillow`

## التشغيل محليًا
```bash
pip install -r requirements.txt
streamlit run app.py
```

## النشر على Streamlit Cloud
1. ارفع هذا المجلد إلى مستودع GitHub باسم (مثال): `jazeera-safety-form`.
2. من [Streamlit Cloud](https://streamlit.io/cloud) اختر **New app**.
3. اختر المستودع والفرع وملف `app.py`.
4. انشر التطبيق ثم خصّص الرابط ليكون:
   ```
   https://jazeera-safety-form.streamlit.app
   ```

> **تنبيه:** الملف `data/safety_notes.csv` يُخزَّن داخل حاوية التطبيق وقد يتم مسحه عند إعادة النشر. لاستخدام تخزين دائم، اربط التطبيق بمصدر بيانات خارجي.
