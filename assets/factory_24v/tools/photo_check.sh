#!/usr/bin/env bash
# Full build rendered from the photo-solved cameras, each render blended over its photo.
set -u
cd .
W=/dev/shm/factory_24v_work; B=$(cat $W/blender_path.txt)/bin/blender; OUT=${1:-$W/p5}; mkdir -p "$OUT"
VIEWS=(--view photo_01=-0.106,-0.442,0.671/-0.131,0.174,-0.117/16.0 --view photo_02=-1.105,-0.013,0.543/-0.220,0.006,0.077/35.3 --view photo_05=0.909,-0.011,0.567/0.028,-0.005,0.094/31.5)
"$B" -b -P assets/factory_24v/build.py -- --no-export ${2:+--parts "$2"} --renders "$OUT" --views "" "${VIEWS[@]}" --samples 40 --size 1400x1050 > "$OUT/log.txt" 2>&1
rg -n "Traceback|Error:|KeyError|Saved" "$OUT/log.txt" | tail -8
uv run --no-project --with pillow python - "$OUT" <<'PY'
import sys
from PIL import Image
W='/dev/shm/factory_24v_work'; out_dir=sys.argv[1]
for n in ('01','02','05'):
    try:
        a=Image.open(f'{W}/ref/photo_{n}.jpg').convert('RGB'); b=Image.open(f'{out_dir}/factory_24v_photo_{n}.png').convert('RGB')
    except Exception as e:
        print(e); continue
    h=700; a=a.resize((int(a.width*h/a.height),h)); b=b.resize((a.width,h))
    out=Image.new('RGB',(a.width*3+20,h),'white'); out.paste(b,(0,0)); out.paste(a,(a.width+10,0)); out.paste(Image.blend(a,b,0.5),(2*a.width+20,0))
    out.save(f'{out_dir}/sbs_{n}.jpg',quality=85); print(n,out.size)
PY
