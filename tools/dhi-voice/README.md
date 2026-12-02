# DHI Voice

- `studio.sh`: ينقّي أي vocal (واتساب ولا تيليفون) ويخليه «استوديو» للإعلانات.
- ElevenLabs (لما يكون المفتاح فالبيئة: Network secret على `api.elevenlabs.io`، الهيدر `xi-api-key`):
  1. `GET /v1/user/subscription` ← الخطة (المجانية ما تسمحش بالإعلانات).
  2. صوت: من المكتبة (`GET /v1/shared-voices?language=ar`) ولا صوت صاحب المتجر (Instant Voice Clone) **غير بموافقتو**.
  3. التوليد: `POST /v1/text-to-speech/{voice_id}/with-timestamps` (التوقيت يخدم للكتابة كلمة بكلمة فـ DHI Motion).
  4. التأكد: نعاودو نسمعو الصوت بـ Whisper ونقارنو مع النص؛ أي كلمة غالطة نكتبوها كيما تتنطق (تشكيل خفيف) ونعاودو.
  5. `studio.sh` ← DHI Motion.
