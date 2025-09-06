# 🎛️ Social Manager (Free) — لوحتي المجانية لإدارة السوشيال

يدير بوستات وفيديوهات فيسبوك + إنستجرام + يوتيوب من مكان واحد، مع دعم إدخال تيكتوك يدويًا مؤقتًا. مبني بـ FastAPI + SQLite + Chart.js.

## ✅ المميزات
- تجميع المنشورات وأرقامها من (IG/FB/YT) بزر واحد.
- ملخص 30 يوم (مشاهدات/لايكات/تعليقات/شيرات).
- إضافة تيكتوك يدويًا (بوست + لقطات مؤشرات).
- مجانًا بالكامل — لا اشتراكات.

## 🚀 التشغيل محليًا
1) افتح Terminal داخل مجلد `backend` ثم:
```bash
python -m venv .venv
# ويندوز: .venv\Scripts\activate
# ماك/لينكس:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```
2) افتح ملف `.env` وأدخل بياناتك:
   - `META_ACCESS_TOKEN` + `FB_PAGE_ID` + `IG_BUSINESS_ID`
   - `YOUTUBE_API_KEY` + `YOUTUBE_CHANNEL_ID`

3) شغل السيرفر:
```bash
uvicorn main:app --reload
```
4) افتح المتصفح على:
```
http://127.0.0.1:8000/
```
سيظهر الواجهة الأمامية الجاهزة.

> ملاحظة: ممكن تفتح `frontend/index.html` مباشرة من الملفات أيضًا.

## 🔐 كيف تجيب التوكينات (مختصر):
- **Instagram/Facebook (Meta Graph API):**
  - أنشئ App على [Meta for Developers].
  - احصل على access token طويل المدى (حوالي 60 يوم).
  - الصلاحيات المقترحة للقراءة: `pages_read_engagement`, `pages_show_list`, `instagram_manage_insights`.
- **YouTube (Data API):**
  - فعّل YouTube Data API وأحصل على **API Key** للقراءة العامة.
  - ضع `YOUTUBE_CHANNEL_ID` لقناتك. (الإحصائيات العامة تكفي للمشاهدة واللايك والتعليقات.)

> **TikTok:** نشر المحتوى عبر API متاح لمن يفعّل **Content Posting API**. التحليلات العامة عبر API ليست متاحة بحرية للجميع الآن؛ لذلك نوفر إدخالًا يدويًا حتى تفعّل حساب مطور على TikTok لاحقًا.

## 🧠 الجدولة (Scheduler)
يمكن تشغيل مجمع تلقائي كل 6 ساعات:
```bash
python scheduler.py
```
(يفترض السيرفر شغال على `http://127.0.0.1:8000`).

## 🧩 ملاحظات تقنية
- قاعدة البيانات: SQLite ملف `social.db` في مجلد `backend`.
- يمكنك الترحيل لاحقًا لـ PostgreSQL بسهولة.
- الكود منظم بحيث تضيف منصات/مقاييس جديدة بلا صعوبة.

## 🛣️ خريطة تطوير لاحقة
- OAuth كامل ليوتيوب (إن أردت رفع فيديوهات).
- نشر ريلز إنستجرام عبر API (لو حسابك Business ومصرح بالصلاحيات).
- تكامل TikTok الرسمي عندما يتم الموافقة على تطبيقك.
- تنبيهات بريد/تليجرام عند تخطي عتبات معينة.
