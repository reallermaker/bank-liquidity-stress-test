# Iranian Bank Liquidity Stress Test | سناریوی نقدینگی بانک‌های ایران

**Mohsen Jalili — University of Tehran** · MIT License

## فارسی

این مخزن مستقل، یک **آزمون فشار فرضیِ فقط وجه نقد** روی سه صورت وضعیت مالی حسابرسی‌شدهٔ بانک‌های ایرانی در دورهٔ منتهی به ۱۴۰۵/۰۶/۳۱ اجرا می‌کند. مبالغ اولیه میلیون ریال‌اند. سناریوهای خروج ۵٪، ۱۰٪ و ۲۰٪ از سپردهٔ مشتریان به‌صورت مفروض انتخاب شده‌اند؛ احتمال وقوع، بحران واقعی، نسبت پوشش نقدینگی نظارتی، کفایت نقدینگی بانک یا احتمال ورشکستگی را نشان نمی‌دهند.

فرمول‌ها: `خروج فرضی = نرخ سناریو × سپردهٔ مشتریان`؛ `پوشش نقدی = موجودی نقد / خروج فرضی`؛ `کسری وجه نقد = max(0, خروج فرضی − موجودی نقد)`. فروش دارایی، استقراض بین‌بانکی، نقدشوندگی اوراق، تعهدات خارج از ترازنامه، واکنش بانک مرکزی و رفتار واقعی سپرده‌گذاران در مدل نیستند.

### نتیجهٔ اجراشده

| بانک | پوشش در ۵٪ | پوشش در ۱۰٪ | پوشش در ۲۰٪ | کسری نقدی سناریوی ۲۰٪، میلیون ریال |
| --- | ---: | ---: | ---: | ---: |
| ملت | ۲٫۴۹ | ۱٫۲۴ | ۰٫۶۲ | ۲٬۰۷۳٬۹۵۰٬۲۴۲ |
| تجارت | ۱٫۹۷ | ۰٫۹۸ | ۰٫۴۹ | ۱٬۸۵۹٬۲۰۱٬۸۷۰ |
| صادرات ایران | ۳٫۱۴ | ۱٫۵۷ | ۰٫۷۸ | ۷۵۷٬۳۸۲٬۱۹۶ |

اعداد جدول گرد شده‌اند؛ [خروجی دقیق](reports/scenario_results.csv) اعشار محاسبه را نگه می‌دارد. کسری وجه نقد در این محاسبه، ناتوانی بانک در پرداخت سپرده نیست؛ فقط فاصلهٔ یک جزء محدود ترازنامه از فرض خروج است.

![پوشش وجه نقد در سناریوها](reports/figures/cash_coverage.svg)

ورودی‌ها از صورت‌های اصلی کدال برای [ملت](https://www.codal.ir/Reports/InterimStatement.aspx?LetterSerial=ObLRHyPDORS0Uw5lAbRLSw%3d%3d)، [تجارت](https://www.codal.ir/Reports/InterimStatement.aspx?LetterSerial=1ohWGp7vUQQQaQQQIDE6esUC9tuw%3d%3d) و [صادرات ایران](https://www.codal.ir/Reports/InterimStatement.aspx?LetterSerial=WZty0ioMLOOObOOOiOOObOOO5XmB9t8Cxw%3d%3d) ثبت شده‌اند. [فایل ورودی](data/iran_bank_statements.csv) زمان انتشار، پایان دوره و پیوند منبع هر مشاهده را دارد. سه بانک بورسی نمایندهٔ کل شبکهٔ بانکی نیستند؛ این تحلیل صرفاً یک سناریوی مقطعی و قابل بازتولید است.

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
.venv/bin/python -m pytest -q
```

## English

An independent, reproducible **cash-only scenario analysis** of three audited Iranian bank disclosures. Illustrative 5%, 10% and 20% customer deposit withdrawals are compared with reported cash. Results are descriptive arithmetic, **not** regulatory liquidity coverage, actual depositor behavior, default probabilities, or bank rankings. Source citations, numerical inputs, full precision results, figure and tests are included above. All bank observations are Iranian; none are from the FDIC or foreign banks.
