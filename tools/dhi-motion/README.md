# DHI Motion

الطبقة المتحركة تاع إعلانات DHI (فوق فيديو عمودي 1080×1920 فيه الهدرة):

- الكتابة تخرج كلمة بكلمة مع الهدرة، والكلمة اللي تتقال على حبة زرقا (`*كلمة*` = كلمة مهمة بالأزرق الفاتح)
- بطاقات المميزات تدخل من الفوق، صورة المنتج تطلع، زوم كل جملة، خط التقدم، «مشهد تمثيلي»، بطاقة السعر، وأصوات خفاف (pop / whoosh)

الألوان: كحلي `#0B1F3A`، أزرق `#2F80ED`، أزرق فاتح `#8EC5FF`، أبيض. الخط: Tajawal (ExtraBold للهدرة، Bold للبطاقات).

```bash
python3 tools/dhi-motion/dhimotion.py tools/dhi-motion/example-okam.json
```

يحتاج: ffmpeg (libass + harfbuzz)، Python 3، Pillow، fontTools. `words.json` = توقيت الكلمات من Whisper (`[{"w","s","e"}]`)؛ السطور فالـ config هي النص المصحّح.
