"""Compare opt-in paths with a synthetic 2x reference and with the default output.

Usage: python3 images.py /path/to/sgsr2_imglab
"""
from array import array
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def signal(x, y, frame, motion):
    left = 16 + (frame if motion else 0)
    if left <= x < left + 17 and 11 <= y < 30:
        i = (int(x-left) * 73 + int(y) * 31 + int(x-left) * int(y) * 11) % 127
        return (45+i, 220-i, 30+i), 0.6
    v = int(95 + 55 * math.sin(x * 0.42 + y * 0.68))
    return (v, v+18, v+45), 0.15


def psnr(errors):
    mse = sum(errors) / len(errors)
    return -10*math.log10(mse) if mse else math.inf


def run(binary, scene, motion):
    w, h, n = 51, 37, 8
    identity = '1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1'
    (scene/'params.txt').write_text(f'{w} {h} {2*w} {2*h} {n} 1 3\n' +
                                     ''.join(f'{int(k == 0)} 0 0 {identity}\n' for k in range(n)))
    for k in range(n):
        color = bytearray()
        depth = array('f')
        for y in range(h):
            for x in range(w):
                rgb, z = signal(x+0.5, y+0.5, k, motion)
                color.extend((*rgb, 255))
                depth.append(z)
        (scene/f'color_{k:03}.rgba').write_bytes(color)
        (scene/f'depth_{k:03}.f32').write_bytes(depth.tobytes())
    reference = [c/255 for y in range(2*h) for x in range(2*w)
                 for c in signal((x+0.5)/2, (y+0.5)/2, n-1, motion)[0]]
    cases = {'3cs': {}, '2cs': {'VARIANT': '2cs'}, 'residual': {'RESIDUAL': '1'},
             '16x16': {'VARIANT': '2cs', 'GROUP': '16x16'},
             '32x8': {'VARIANT': '2cs', 'GROUP': '32x8'}, 'thermal': {'VARIANT': 'thermal'},
             'rcas': {'SHARP': '0.5'}, 'rcas16': {'SHARP': '0.5', 'RCAS_FP16': '1'}}
    cases.update({'out1600': {}, 'out1728': {}})
    outputs = {}
    for label, options in cases.items():
        env = {k:v for k,v in os.environ.items() if not k.startswith('DM_VK_SGSR2_')}
        env.update({'DM_VK_SGSR2_'+k:v for k,v in options.items()})
        env.pop('IMGLAB_OUTPUT_WIDTH', None)
        if label.startswith('out'):
            env['IMGLAB_OUTPUT_WIDTH'] = label[3:]
        proc = subprocess.run([binary, scene], env=env, capture_output=True, text=True)
        if proc.returncode or 'validation 0 error(s)' not in proc.stdout:
            raise RuntimeError(proc.stderr + proc.stdout)
        marker = {'2cs': 'experimental 2cs ready', 'rcas16': 'rcas16 pass compiled'}.get(label)
        if marker and marker not in proc.stderr:
            raise RuntimeError(f'{label} unavailable on this Vulkan device')
        if label == 'thermal':
            switches = [line.split('selected ')[1] for line in proc.stderr.splitlines() if 'selected ' in line]
            assert switches == ['2cs', '3cs', '2cs'], switches
        values = array('f', (scene/f'out_{n-1:03}.f32').read_bytes())
        rgb = [v for i,v in enumerate(values) if i % 4 != 3]
        assert len(rgb) == len(reference) and all(map(math.isfinite,rgb))
        outputs[label] = rgb
        score = psnr([(a-b)**2 for a,b in zip(rgb,reference)])
        delta = psnr([(a-b)**2 for a,b in zip(rgb,outputs['3cs'])])
        print(f'{label:8} motion={int(motion)} PSNR ground truth={score:.3f} vs 3cs={delta:.3f} dB')
        assert score > 18, (label, score)
    assert max(abs(a-b) for a,b in zip(outputs['rcas'],outputs['rcas16'])) < 0.005
    assert outputs['16x16'] == outputs['2cs'] == outputs['32x8']
    if motion:
        assert outputs['residual'] != outputs['3cs'], 'residual never changed a pixel'
    else:
        assert outputs['residual'] == outputs['3cs'], 'residual changed a static scene'


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        for moving in (False, True):
            run(Path(sys.argv[1]).resolve(), Path(directory), moving)
