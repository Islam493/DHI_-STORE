#!/bin/bash
# norm.sh in.wav out.wav  → 2-pass loudnorm -14 LUFS / -1.5 dBTP
J=$(ffmpeg -nostdin -hide_banner -i "$1" -af loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p')
P=$(python3 -c 'import json,sys;d=json.loads(sys.argv[1]);print("measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s"%(d["input_i"],d["input_tp"],d["input_lra"],d["input_thresh"],d["target_offset"]))' "$J")
ffmpeg -nostdin -v error -y -i "$1" -af "loudnorm=I=-14:TP=-1.5:LRA=9:$P:linear=true,aresample=48000" -c:a pcm_s16le "$2"
