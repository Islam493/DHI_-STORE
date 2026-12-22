# O-KAM 4G ads — the exact voice prompts (to regenerate after ElevenLabs Starter)

**Price changed (Dec 22): 34,000 DA, confirmed by the owner.** The Dec 5 videos he has still say 32,000 (voice + card),
so they must not be used. The work folder (his 7 shop clips, the AI stills, voice/a1-a3.wav, the renders) was lost
with the old container: a rebuild needs the 7 clips + his montage DHI_Pub_montage.mp4 again. With no old voice file,
conform.py has nothing to follow: generate the full new takes, run Whisper, and re-time the caption lines in build.py.

The Dec 5 voices were made on the **free** plan: not licensed for ads. After the upgrade, generate the
same text with the same voice and model, then lay it on the old timeline so the edit does not move:

    W=<session dir>; S=$W/scratchpad
    $W/asr/bin/python tools/dhi-voice/conform.py $S/okam4g/voice/a2.wav new_take.mp3 a2_new.wav --models $W/asr/models
    tools/dhi-voice/norm.sh a2_new.wav $S/okam4g/voice/a2.wav      # keep a copy of the free one first (a2_free.wav)
    AUDIO_ONLY=1 python3 tools/dhi-ads/okam4g/build.py 2

Try both takes of each generation and keep the one with the smaller stretches (conform prints them;
over ±12 % is flagged). Ad 1's old file was sped up x1.05, conform takes care of it (the ratios come out near 1.05).

Model `eleven_v4`, ElevenLabs flow `MDJph4zIwRGNNkG4BhcA`.

## Ad 1 «موتور البير» — Khaled `o45XAbRbr5ELmcWDkzAH`
```
[sad] قدّاش من فلاح ناض الصباح… لقا موتور البير راح!
[pause]
الأرض بعيدة، لا ضو لا ويفي… وشكون يحرسها فالليل؟
[pause]
[warmly] هادي كاميرا كاتر جي بالطاقة الشمسية.
تحطّلها لابيس، موبيليس، جيزي ولا أوريدو… وتتشارجا وحدها بالشمس.
فيها زوج كاميرات: وحدة فيكس، ووحدة تدور على كل جيهة.
وتشوف أرضك من تيليفونك… حتى فنص الليل.
وإذا قرّب شي واحد، تشعلّو الضو والإنذار!
[pause]
ربعة وثلاثين ألف دينار، والتوصيل مجاني… وما تخلّص حتى توصلك.
[softly] رقد مهني… وعينك على رزقك. [warmly] اطلبها دروك.
```

## Ad 2 «الساعة 3» — Ayyoub `JvNKdNXWUbl2cNBNljB9`
```
[whispers] الساعة ثلاثة تاع الليل… تيليفونك يصوني.
[nervous] حركة فالشانطي!
[pause]
تحلّ التطبيق… وتشوف كلش بالمباشر، حتى فالظلام.
[dramatically] تشعل الضو والإنذار من تيليفونك…
[excited] وهو يهرب!
[pause]
[warmly] وانت فدارك… مرتاح.
هادي كاميرا كاتر جي بالطاقة الشمسية: لا ويفي، لا ضو.
تخدم بلابيس، موبيليس، جيزي ولا أوريدو.
زوج عدسات، تدور على كل جيهة، وضد الماء.
[pause]
ربعة وثلاثين ألف دينار، التوصيل مجاني، وتخلّص كي توصلك.
[excited] اطلبها دروك!
```

## Ad 3 «يقطع الضو» — Ayyoub `JvNKdNXWUbl2cNBNljB9`
```
[serious] أول حاجة يديرها السرّاق… يقطع الضو!
[pause]
والكاميرا اللي تخدم بالضو والويفي… تطفى.
[pause]
[excited] هادي لا! كاميرا كاتر جي بالطاقة الشمسية.
تخدم بالشمس، وبلابيس تاعك: موبيليس، جيزي ولا أوريدو.
زوج عدسات: وحدة فيكس، ووحدة تدور على كل جيهة.
تشوف حتى فالليل، فيها إنذار بالصوت والضو، وضد الماء.
[warmly] وماشي صور من الأنترنت… هادي عندنا فالمحل.
ربعة وثلاثين ألف دينار، التوصيل مجاني لثمنية وخمسين ولاية، وتخلّص كي توصلك.
[excited] اطلبها دروك!
```

If the camera has **no siren**, change «الضو والإنذار» to «الضو» (ads 1 and 2) and «فيها إنذار بالصوت والضو» to
«فيها ضو يشعل وحدو» (ad 3) — then the words move and the captions in build.py must follow (lines + chips).

## TikTok (ECOMRETAIL_adv 7685785855876825104, EUR, paused)
- campaign `1883826336140449` «OKAM 4G SOLAIRE - 3 VIDEOS - 6 DEC» (Sales → website)
- ad group `1883826404121681` «RJAL 25-54 DZ - ACHAT»: Algeria `2589581`, men 25–54, TikTok only,
  CONVERT / SHOPPING on CAMPIX2 `7686088987378843666`, lowest cost, smooth, €20/day (the minimum), downloads off
- images: avatar `ad-site-i18n-sg/20261206c7c7b9e49e52ef71413eba50`, covers
  `…c7c78e6f32aed96b4235bb0a` (1), `…c7c790d4accf3c054fb7865e` (2), `…c7c738353807f52748ee9c5d` (3)
  (prefix `ad-site-i18n-sg/20261206`)
- ads (to create once the voice is licensed): SINGLE_VIDEO, identity CUSTOMIZED_USER «DHI Electronics»,
  `aigc_disclosure_type=SELF_DISCLOSURE` (AI voice; AI pictures in 1 and 2), CTA ORDER_NOW,
  `https://www.dhielectronics.store/products/okam-pro-4g-solar-dual?utm_source=tiktok&utm_medium=paid&utm_campaign=okam4g_6dec&utm_content=adN`
  videos: push the mp4 to this branch, `file_video_ad_upload` UPLOAD_BY_URL with the raw.githubusercontent URL (commit SHA).
