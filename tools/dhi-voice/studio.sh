#!/usr/bin/env bash
# صوت «استوديو» لإعلانات DHI: ينحّي الوشوشة، ينقّي الصوت الثقيل، يزيد الوضوح، يسوّي القوة، ويخليه قد تيك توك (-14 LUFS)
# usage: tools/dhi-voice/studio.sh input.(wav|mp3|ogg|m4a) output.wav
set -euo pipefail
ffmpeg -v error -y -i "$1" -vn -ac 1 -ar 48000 -af "highpass=f=85,afftdn=nf=-28:tn=1,equalizer=f=250:t=q:w=1.2:g=-3,equalizer=f=3200:t=q:w=1.0:g=3,equalizer=f=9000:t=h:w=2000:g=2,deesser=i=0.4,acompressor=threshold=-20dB:ratio=3.5:attack=8:release=120:makeup=4,alimiter=limit=0.95,loudnorm=I=-14:TP=-1.5:LRA=9" "$2"
