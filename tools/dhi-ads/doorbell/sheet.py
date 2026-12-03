import subprocess, sys
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]
ts = [float(x) for x in sys.argv[3].split(',')]
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 9
w = int(sys.argv[5]) if len(sys.argv) > 5 else 200
h = int(w * 16 / 9)
ims = []
for t in ts:
    p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', src, '-frames:v', '1', '-vf', f'scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    im = Image.frombytes('RGB', (w, h), p) if len(p) == w * h * 3 else Image.new('RGB', (w, h), 'red')
    d = ImageDraw.Draw(im); d.rectangle([0, 0, 52, 16], fill='black'); d.text((3, 2), f'{t:.1f}', fill='yellow')
    ims.append(im)
rows = (len(ims) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * h), 'white')
for i, im in enumerate(ims):
    S.paste(im, ((i % cols) * w, (i // cols) * h))
S.save(out, quality=88)
