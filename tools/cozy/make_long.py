#!/usr/bin/env python3
"""Build a long ambience video (e.g. 8 h) from Omni clips + a seamless audio loop.

usage: make_long.py cozy/long/<job>.json out_dir
job json: {"clips_dir": "cozy/vid", "idle": ["camp02_idle_a", ...], "actions": [["camp02_cat", 150], ...],
           "roi": [x0, y0, x1, y1], "audio": "cozy/audio/x.flac", "image": "cozy/img/x.png",
           "master_minutes": 10, "hours": 8, "meta": {...title/description/tags...},
           "no_pop_fix": ["clip names to skip fix_pop for (e.g. 720p clips whose biggest jump is real animal motion)"]}
Steps: smooth AI chunk pops -> assemble master (native fps, trimmed ends, 1 s crossfades) ->
smooth animal area -> make the master loop seamlessly (tail crossfades into head) ->
repeat master with stream copy -> loop audio -> mux. Also writes thumb.jpg + meta.json.
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
job_p, out = sys.argv[1], sys.argv[2]
J = json.load(open(job_p)); os.makedirs(out, exist_ok=True)
tmp = os.path.join(out, 'work'); os.makedirs(tmp, exist_ok=True)
py = sys.executable
def run(*a): print('+', ' '.join(map(str, a))[:300], flush=True); subprocess.run(list(map(str, a)), check=True)
def dur(p): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).decode())

fixed = {}
for name in set(J['idle']) | {a[0] for a in J['actions']}:
    dst = os.path.join(tmp, f'fx_{name}.mp4')
    if name in J.get('no_pop_fix', []):   # real motion (not a chunk pop) would be ghosted by the blend
        fixed[name] = os.path.abspath(os.path.join(J['clips_dir'], name + '.mp4')); continue
    run(py, os.path.join(HERE, 'fix_pop.py'), os.path.join(J['clips_dir'], name + '.mp4'), dst)
    fixed[name] = dst
XF = 1.0
master_min = float(J.get('master_minutes', 10))
raw = os.path.join(tmp, 'master_raw.mp4')
cwd = os.getcwd(); os.chdir(tmp)
run(py, os.path.join(HERE, 'assemble.py'), 'assembled.mp4', os.path.abspath(os.path.join(cwd, J['audio'])),
    master_min + XF / 60, ','.join(os.path.abspath(fixed[n]) for n in J['idle']),
    *[f'{os.path.abspath(fixed[n])}@{t}' for n, t in J['actions']])
os.chdir(cwd)
run('ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(tmp, 'assembled.mp4'), '-an', '-c:v', 'copy', raw)
sm = os.path.join(tmp, 'master_smooth.mp4')
run(py, os.path.join(HERE, 'smooth_roi.py'), raw, sm, *J['roi'])
# seamless video loop: body [XF+P, L] + xfade(tail [L, L+XF] -> head [0, XF+P]); the last P s are pure head,
# so the final frame is exactly the frame before body's first frame.
L = master_min * 60
P = 0.25
master = os.path.join(tmp, 'master.mp4')
fc = (f"[0:v]split=3[a][b][c];[a]trim={XF + P}:{L},setpts=PTS-STARTPTS[body];"
      f"[b]trim={L}:{L + XF},setpts=PTS-STARTPTS[tail];[c]trim=0:{XF + P},setpts=PTS-STARTPTS[head];"
      f"[tail][head]xfade=transition=fade:duration={XF}:offset=0[j];[body][j]concat=n=2:v=1:a=0[v]")
run('ffmpeg', '-y', '-loglevel', 'error', '-i', sm, '-filter_complex', fc, '-map', '[v]',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', str(J.get('crf', 28)), '-pix_fmt', 'yuv420p',
    '-g', '240', '-movflags', '+faststart', master)
md = dur(master); print('master seconds', md)
total = float(J.get('hours', 8)) * 3600
reps = int(total // md) + 1
lst = os.path.join(tmp, 'list.txt')
open(lst, 'w').write(''.join(f"file '{os.path.abspath(master)}'\n" for _ in range(reps)))
vlong = os.path.join(tmp, 'video_long.mp4')
run('ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-t', total, '-c', 'copy', vlong)
alng = os.path.join(tmp, 'audio_long.m4a')
run('ffmpeg', '-y', '-loglevel', 'error', '-stream_loop', '-1', '-i', J['audio'], '-t', total,
    '-c:a', 'aac', '-b:a', '192k', alng)
final = os.path.join(out, 'video.mp4')
run('ffmpeg', '-y', '-loglevel', 'error', '-i', vlong, '-i', alng, '-map', '0:v', '-map', '1:a', '-c', 'copy',
    '-t', total, final)
run('ffmpeg', '-y', '-loglevel', 'error', '-i', J['image'], '-vf', 'scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720',
    '-q:v', '2', os.path.join(out, 'thumb.jpg'))
meta = dict(J['meta']); meta['publish_at'] = J.get('publish_at')
json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1, ensure_ascii=False)
for f in (vlong, alng, raw): os.remove(f)
print('FINAL', final, 'seconds', dur(final), 'bytes', os.path.getsize(final))
