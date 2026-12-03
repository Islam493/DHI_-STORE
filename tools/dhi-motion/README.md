# DHI Motion

الطبقة المتحركة تاع إعلانات DHI (فوق فيديو عمودي 1080×1920 فيه الهدرة):

- الكتابة تخرج كلمة بكلمة مع الهدرة، والكلمة اللي تتقال على حبة زرقا (`*كلمة*` = كلمة مهمة بالأزرق الفاتح)
- بطاقات المميزات تدخل من الفوق، صورة المنتج تطلع، زوم كل جملة، خط التقدم، «مشهد تمثيلي»، بطاقة السعر، وأصوات خفاف (pop / whoosh)

الألوان: كحلي `#0B1F3A`، أزرق `#2F80ED`، أزرق فاتح `#8EC5FF`، أبيض. الخط: Tajawal (ExtraBold للهدرة، Bold للبطاقات).

```bash
python3 tools/dhi-motion/dhimotion.py tools/dhi-motion/example-okam.json
```

يحتاج: ffmpeg (libass + harfbuzz)، Python 3، Pillow، fontTools. `words.json` = توقيت الكلمات من Whisper (`[{"w","s","e"}]`)؛ السطور فالـ config هي النص المصحّح.

### الـ config (JSON)

- `video`, `words`, `out`, `work`, `fontsdir`، و`start` / `end` (ثواني).
- `lines`: `[بداية, نهاية, "النص *بالكلمات المهمة*"]`. **رقم رابع (اختياري) = علو السطر** (y) لهاد السطر برك: مثلاً 330 فوق كي تكون شاشة التيليفون تعمّر التحت. بلاه = `caption_y`.
- `caption_y` (1080)، `caption_size` (96)، `caption_max_width` (860)، `zoom` (1.07).
- `chips`: `[بداية, نهاية, "النص"]` يدخلو من الفوق على `chip_y` (300)، مع whoosh.
- `pops`: صور المنتج تطلع (`start`, `end`, `image`, `x`, `y`, …) مع pop.
- `ai_label`: `[[بداية, نهاية]]` ← «مشهد تمثيلي» فوق المشاهد المصنوعة بالـ AI.
- `price`: `{start, end, price, sub, y}` بطاقة السعر مع pop.
- `logo` **(جديد)**: `{"image": "public/logo.png", "x": 36, "y": 120, "size": 128, "opacity": 0.95}` ← لوغو DHI فالركن طول الفيديو.
