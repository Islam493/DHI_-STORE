---
name: algerian-darija-voice
description: Generate voiceovers in Algerian Darija (الدارجة الجزائرية) for ads, reels, product videos and UGC, with ElevenLabs voices that speak Algerian Arabic natively. Use whenever the user wants a voice, voiceover, VO, narration, audio ad or spoken script in Algerian dialect, Darija, "باللهجة الجزائرية", "بالدزيري", or for an Algerian audience, and when they want to fix a Darija voiceover that sounds Middle-Eastern, Moroccan or like formal Arabic (فصحى).
---

# Algerian Darija voice

Goal: audio that an Algerian listener hears as one of their own, not as formal Arabic read with an accent.

## 1. Pick a voice (ElevenLabs connector)

Use the ElevenLabs connector (`creative_generate_speech`). These library voices are tagged Algerian (checked 2026-12-12). Confirm they still exist with `creative_list_voices` (languages `["ar"]`, accent `algerian`) before using one. Never invent a voice_id.

| voice_id | Name | Best for |
| --- | --- | --- |
| `JvNKdNXWUbl2cNBNljB9` | Ayyoub Mahamdi | Energetic, persuasive: ads, promos, short-form (default for ads) |
| `tBRg3CVXzLEo4QScAJVD` | Ilyas osm | Western Darija (Oran region), studio quality: business, narration |
| `o45XAbRbr5ELmcWDkzAH` | Khaled – Calm & Natural | Calm, warm, conversational: UGC, testimonials |
| `NVRXBDmA6I8ZAldiUWuB` | Achraf | Darija voiceover |
| `jpofSqItAIlT4TLP5CrK` | Abu Muneeb | Calm storytelling, longer narration |

All five are male. For a female voice, search again (`gender: "female"`, `languages: ["ar"]`, search "algerian" / "darija" / "maghreb"). If none fits, design one with `creative_design_voice`. Write the description in English: "young Algerian woman, speaks Algerian Darija from Algiers, warm and natural, social-media ad tone". Give a Darija sample line, then save the chosen preview with `creative_save_designed_voice`.

Model: call `creative_get_model_guide` when unsure. Prefer the newest model the guide says supports Arabic (eleven_v3 or eleven_v4, which also take audio tags such as `[excited]` or `[laughs]`). Fall back to `eleven_multilingual_v2` if pronunciation degrades. Generation spends credits. Never re-call to retry; leave `generations_count` at its default so the user can pick.

## 2. Write the script in real Darija

The text drives the accent more than the voice does. Write it as Algerians speak:

- Use Arabic script, spelled as pronounced: واش راك، كيفاش، بزاف، درك/ضرك، نتاع، ماشي، راني، راهو، خويا، صحا، يعطيك الصحة، ڨاع، شحال، علاش، هاذي، هاذاك.
- Keep everyday French loanwords that Algerians really use, written in Arabic letters: لا ليفريزون (livraison)، الكوموند (commande)، البرومو، الكاليتي، طوموبيل، تيليفون. Write "التوصيل لـ 58 ولاية" only if the number is still right. Check the current count of wilayas first.
- Do not use formal Arabic grammar: no "إنّ"، "سوف"، "لديكم"، "يمكنكم". Say "راهي"، "رايحين"، "عندكم"، "تقدرو".
- For the sound "g", write ڨ (Algerian convention), for example ڨاع، ڨال (in dialects that pronounce it so).
- Prices: write them as said in Algeria, for example "ألفين وخمسمية دينار" or "ميتين ألف" (centimes, as people actually say it). Ask the user which one their audience uses.
- Brand names in Latin script are often misread. Spell them phonetically in Arabic, or test both versions.
- Short sentences. Use "..." or a comma for breathing pauses. One idea per line for ads.
- Region matters: Algiers/centre, Oran/west and Constantine/east differ. Ask the target region when it matters, and pick Ilyas for western Darija.

Ad structure that works in Algeria: a hook in the first 2 seconds, the problem in Darija, the product as the fix, proof (a quick demo or a customer), then the offer: "الدفع عند الاستلام" (cash on delivery) and delivery to the customer's wilaya. End with a clear call to action: "كومندي درك" / "ابعثلنا ميساج".

## 3. Check before delivering

1. Listen to each take, or transcribe it with ElevenLabs Scribe (`creative_transcribe_audio` or the speech-to-text skill) and compare the text with the script. Words that come back wrong point to the spellings to fix.
2. Flag anything that sounds Moroccan, Egyptian, Gulf or formal. Change the spelling or wording, then regenerate only those lines.
3. Tell the user which voice and model you used, and that a native speaker should approve the final take before money is spent on ads.

Be honest: no TTS is perfect in Darija. These voices come closest. Spelling the script the Algerian way is what gets it to sound right.

## 4. Backup: Microsoft Azure Algerian voices

Azure Speech has official Algerian Arabic neural voices: `ar-DZ-AminaNeural` (female) and `ar-DZ-IsmaelNeural` (male). They lean closer to formal Arabic than the ElevenLabs voices. Use SSML with `xml:lang="ar-DZ"` on the region endpoint `https://<region>.tts.speech.microsoft.com/cognitiveservices/v1`. The westeurope key saved on this environment returned 401 (invalid or expired) on 2026-12-12. The user must renew it in the environment settings before this path works.

## Pairs well with

ugc-ad-scripts, hook-writing and viral-hook-formats for the script. caption-animation and short-editing to burn Darija captions. hyperframes or remotion to put the voice on a product video. dubbing to turn a foreign ad into Darija.
