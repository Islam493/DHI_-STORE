# DHI Voice

- `studio.sh in out.wav`: ينقّي أي vocal (واتساب ولا تيليفون) ويخليه «استوديو» للإعلانات.
- `norm.sh in.wav out.wav`: يسوّي العلو لـ -14 LUFS (تيك توك/ريلز) بلا ما يكسّر الصوت.
- `mix.py mix.json out.wav`: يخلط الهدرة مع المؤثرات (بلا موسيقى). المؤثرات **تنقص 15 dB وحدها كي يهدر الصوت** وترجع فالسكتات، وفالأخير يقول إذا كاين مؤثر قريب للصوت بزاف (لازم ≤ -12 dB). `mix.py --sfx DIR` يخرّج أصوات الدار (dingdong، ring، shutter، whoosh: كامل مصنوعين بالكود، بلا مشكل رخصة).
  - القاعدة: المؤثر المهم (الرنّة، الجرس) **فالسكتة** تاع الهدرة، ولا 0.3–0.4 ث قبل اللقطة تاعو (J-cut). ما نحطوهش فوق كلمة مهمة.

## ElevenLabs (بالموصّل «ElevenLabs» تاع claude.ai)

الأدوات `mcp__ElevenLabs__creative_*`. التحميل تاع الملفات يحتاج `elevenlabsusercontent.com` فالشبكة تاع البيئة (مزاد فـ Default).

1. `account_get_usage` ← الخطة. **المجانية ماهيش للإعلانات** (الرخصة التجارية من Starter): كل ما يخرج للإشهار يتولّد بعد الترقية.
2. الصوت (من `creative_list_voices`، `languages: ["ar"]`، بحث `algerian`):
   - **Ayyoub Mahamdi** `JvNKdNXWUbl2cNBNljB9`: جزائري، حماسي، للإشهار ← هو اللي اخترنا.
   - البدائل: Khaled `o45XAbRbr5ELmcWDkzAH` (هادي، عينتو بالدارجة)، Ilyas `tBRg3CVXzLEo4QScAJVD`، Achraf `NVRXBDmA6I8ZAldiUWuB`.
   - صوت صاحب المتجر (clone) **غير بموافقتو**.
3. النص (`eleven_v4`):
   - دارجة بالحروف العربية، شدّة وين يلزم («يعيّطلي»).
   - الأسعار والأرقام بالحروف: «خمسة آلاف وتسعمية دينار»، «ثمنية وخمسين ولاية» (فالشاشة نكتبوها أرقام).
   - `[excited]` / `[curious]` / `[warmly]` قبل الجملة، و`[pause]` بين الجمل باش نقطّعو فالسكات.
   - `estimate_only` قبل، ومن بعد `creative_generate_speech` (2 takes) ← `creative_get_flow_run_status` (فيه توقيت كل كلمة).
4. التأكد: Whisper (`$W/asr/listen.py … large-v3-turbo … ar`) على كل take؛ نختارو أحسن جملة من كل take ونقطعو فوسط السكات (`silencedetect`).
5. `norm.sh` ← `mix.py` (المؤثرات) ← DHI Motion (`words.json` من توقيت ElevenLabs، والسطور هوما النص اللي يبان).
