#!/usr/bin/env python3
"""Assemble a long ambience master from Veo clips that share first/last frame.

Timeline: idle clip repeated; action clips dropped in at set times. Each join gets a short
crossfade so tiny first/last-frame differences never show. Audio = separate ambience track.
Usage: assemble.py out.mp4 audio.wav minutes idleA.mp4,idleB.mp4 action1.mp4@sec action2.mp4@sec ...
Clips keep their native frame rate (no 24->30 judder). TRIM s are cut from both ends of every clip
(AI clips slow down there to meet the shared first/last frame) and joins crossfade over XF s.
"""
import subprocess, sys, json, os

out, audio, minutes, idles = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4].split(',')
actions = sorted((float(a.split('@')[1]), a.split('@')[0]) for a in sys.argv[5:])
XF = 1.0
TRIM = 0.5

def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                          '-of', 'csv=p=0', p]).decode())

total = minutes * 60
seq, t, ai = [], 0.0, 0
import random
rnd = random.Random(7)
last_idle = None
while t < total:
    if ai < len(actions) and t >= actions[ai][0]:
        clip = actions[ai][1]; ai += 1
    else:
        choices = [c for c in idles if c != last_idle] or idles
        clip = rnd.choice(choices); last_idle = clip
    seq.append(clip); t += dur(clip) - 2 * TRIM - XF

# normalise every clip to the same format, then chain xfades
tmp = 'asm_tmp'; os.makedirs(tmp, exist_ok=True)
norm = {}
for c in set(seq):
    p = os.path.join(tmp, os.path.basename(c))
    L = dur(c) - 2 * TRIM
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(TRIM), '-t', f'{L:.3f}', '-i', c, '-an', '-vf',
                    'scale=1920:1080:flags=lanczos,format=yuv420p', '-c:v', 'libx264',
                    '-preset', 'veryfast', '-crf', '18', p], check=True)
    norm[c] = p
# chain in blocks to keep filter graphs small
def chain(files, dst):
    inputs, fl, off, last = [], [], 0.0, '0:v'
    for i, f in enumerate(files):
        inputs += ['-i', f]
    acc = dur(files[0])
    for i in range(1, len(files)):
        off = acc - XF
        lbl = f'v{i}'
        fl.append(f'[{last}][{i}:v]xfade=transition=fade:duration={XF}:offset={off:.3f}[{lbl}]')
        last = lbl; acc = off + dur(files[i])
    cmd = ['ffmpeg', '-y', '-loglevel', 'error'] + inputs
    if fl:
        cmd += ['-filter_complex', ';'.join(fl), '-map', f'[{last}]']
    cmd += ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', dst]
    subprocess.run(cmd, check=True)

files = [norm[c] for c in seq]
blocks = []
for b in range(0, len(files), 20):
    dst = os.path.join(tmp, f'block{b:04d}.mp4'); chain(files[b:b + 20], dst); blocks.append(dst)
video = os.path.join(tmp, 'video.mp4')
chain(blocks, video)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', video, '-stream_loop', '-1', '-i', audio,
                '-t', str(total), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k',
                out], check=True)
print(json.dumps({'clips': len(seq), 'actions': [a[1] for a in actions], 'seconds': total}))
