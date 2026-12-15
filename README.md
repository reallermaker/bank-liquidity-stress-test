# Iranian Bank Liquidity Stress Lab | آزمون فشار نقدینگی بانک‌های ایران

**Mohsen Jalili — University of Tehran** · Python 3.12 · MIT License

## فارسی

این پروژه یک دفتر محاسبات پژوهشی برای **آزمون سناریویی نقدینگی سه بانک ایرانی** است. چهار ماندهٔ واقعی (دارایی، وجه نقد، سپردهٔ مشتریان، حقوق مالکانه) از صورت‌های مالی حسابرسی‌شدهٔ شش‌ماههٔ منتهی به ۱۴۰۵/۰۶/۳۱ در کدال استخراج شده‌اند. بخش‌های «دارایی قابل فروش»، «مطالبات وصولنی» و رفتار خروج سپرده **فرض‌های شفاف مدل‌اند، نه دادهٔ مشاهده‌شده**. بنابراین خروجی‌ها ارزیابی سلامت بانک، پیش‌بینی بحران، LCR یا NSFR رسمی نیستند.

### داده، روش و نتایج اجراشده

منبع اصلی: [ملت](https://www.codal.ir/Reports/InterimStatement.aspx?LetterSerial=ObLRHyPDORS0Uw5lAbRLSw%3d%3d)، [تجارت](https://www.codal.ir/Reports/InterimStatement.aspx?LetterSerial=1ohWGp7vUQQQaQQQIDE6esUC9tuw%3d%3d)، [صادرات ایران](https://www.codal.ir/Reports/InterimStatement.aspx?LetterSerial=WZty0ioMLOOObOOOiOOObOOO5XmB9t8Cxw%3d%3d). [داده با تاریخ انتشار](data/iran_bank_statements.csv) و [تعریف ستون‌ها](data/README.md) همراه کد هستند. مبالغ میلیون ریال‌اند.

مدل ترازنامه‌متوازن هر روز خروج سپرده، وصول فرضی، تأمین مالی محدود و فروش محدود دارایی را فقط یک بار ثبت می‌کند. فروش، موجودی دارایی و حقوق مالکانه را به اندازهٔ ارزش دفتری و زیان کاهش می‌دهد. افق‌های ۷، ۳۰ و ۹۰ روز؛ سناریوهای پایه، متوسط، شدید و ترکیبی؛ آزمون معکوس، ۲۰۰ مسیر عدم‌قطعیت شرطی و جابه‌جایی ایستای نقد/دارایی در [تنظیمات](configs/scenarios.json) تعریف شده‌اند.

| بانک | پوشش وجه نقد در خروج فرضی ۲۰٪ | نخستین تقاضای پرداخت‌نشده در سناریوی شدید ۳۰روزه | آستانهٔ معکوس خروج تجمعی ۳۰روزه |
|---|---:|---:|---:|
| ملت | ۰٫۶۲۲ | روز ۲۶ | ۱۷٫۰۳٪ |
| تجارت | ۰٫۴۹۱ | روز ۱۸ | ۱۲٫۷۸٪ |
| صادرات ایران | ۰٫۷۸۴ | روز ۳۰ | ۱۹٫۳۲٪ |

اینها **نتایج محاسبه روی مقادیر واقعی اولیه و فروض سناریویی** هستند؛ روزها و آستانه‌ها مشاهدات تاریخی نیستند. وجه نقد اولیه می‌تواند پیش از اولین تقاضای پرداخت‌نشده به صفر برسد و فروش دارایی بخشی از تقاضا را پوشش دهد. در سناریوی پایه و متوسط ۳۰روزه تقاضای پرداخت‌نشده ثبت نشد. [خروجی کامل](reports/engine_summary.csv)، [مسیرهای روزانه](reports/daily_paths.csv)، [عدم‌قطعیت مشروط](reports/conditional_monte_carlo.csv)، [آزمون معکوس](reports/reverse_stress.csv) و [بهینه‌سازی](reports/optimization.csv) منتشر شده‌اند.

![پوشش نقد اولیه و خروج فرضی](reports/figures/cash_coverage.svg)

![زیان فروش فرضی سناریوی شدید](reports/figures/severe_sale_loss.svg)

### نصب و اجرای بازتولیدپذیر

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py cash-only --observed-through 2026-12-15
.venv/bin/python main.py engine --observed-through 2026-12-15
.venv/bin/python -m pytest -q
.venv/bin/streamlit run dashboard/app.py
```

برای فایل Excel با همان ستون‌ها: `pip install -e '.[excel]'` و تابع `load_disclosures(path, observed_through)`؛ دادهٔ جدید باید URL منبع و زمان انتشار داشته باشد. محاسبات CSV پیش‌فرض با فایل موجود انجام می‌شود. تحلیل دقیق LCR/NSFR به شکست سپرده و دارایی، وضعیت وثیقه، تعهدات، سررسید و طبقه‌بندی HQLA نیاز دارد. توابع `basel.py` فقط مثال‌های طبقه‌بندی‌شده و **Proxy ناقص** را می‌پذیرند؛ از دادهٔ جمعی کدال هیچ نسبت نظارتی استخراج نشده است.

[گزارش پژوهشی فارسی و خلاصهٔ انگلیسی](reports/STUDY_FA.md) فرمول، فروض، تحلیل حساسیت، محدودیت‌ها و [منابع BIS](https://www.bis.org/committees/bcbs/basel-framework/standard/lcr) را مستند می‌کند. بخش‌های ماژولار `balance.py`, `engine.py`, `analysis.py`, `basel.py`, `data_loader.py` و آزمون‌های مالی در `tests/` قرار دارند. ۱۴ آزمون محلی پاس شده‌اند؛ GitHub Actions نیز در هر push اجرا می‌شود.

### محدودیت پژوهش

فقط سه بانک بورسی در یک مقطع پوشش دارند. نرخ‌های خروج، Haircut، وصول، ترکیب سپرده و توان فروش از تاریخچه برآورد نشده‌اند. فراوانی شکست در مونت‌کارلو تنها مشروط به توزیع‌های فرضی است. نرخ بازده بهینه‌سازی گزارش عملکرد بانک نیست. از دادهٔ آمریکا استفاده نشده و اعتبارسنجی تاریخی بحران بانکی ادعا نمی‌شود. نسبت بیمه‌نشده، تمرکز، شکاف سررسید واقعی و برنامهٔ تأمین مالی اضطراری به دادهٔ جزئی‌تر نیاز دارند.

## English

This open research project models **Iranian banks only**. Three audited H1 1405 CODAL balance sheets supply actual cash, customer deposits, total assets and equity. A daily, accounting-balanced scenario engine layers explicitly *assumed* deposit runoff, collections, constrained funding and fire sales over those disclosed aggregates. It runs 7/30/90-day horizons, reverse stress, conditional Monte Carlo and a small static asset-transfer optimization. The table and figures above are reproducible outputs, **not observed bank runs, calibrated probabilities or regulatory LCR/NSFR**. See the [Persian study and English abstract](reports/STUDY_FA.md), [data dictionary](data/README.md), [config](configs/scenarios.json), and commands above.

Basel references: [liquidity risk principles](https://www.bis.org/publications/200809-guidelines-principles-sound-liquidity-risk-management-and-supervision), [LCR framework](https://www.bis.org/committees/bcbs/basel-framework/standard/lcr), [NSFR framework](https://www.bis.org/committees/bcbs/basel-framework/standard/nsf). These international standards inform conceptual boundaries; the repository does not assert compliance by any Iranian bank.
