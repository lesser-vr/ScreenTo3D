"""Exercise the app's file preflight with an independent FFmpeg decode."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
MEDIA_TOOLS = Path(os.environ.get('SCREENTO3D_TEST_MEDIA', ROOT / 'out/ffmpeg-shared-9.0.1'))
sys.path.insert(0, str(ROOT / 'v1'))

from screento3d_app.pipeline import probe_video
from screento3d_app.resources import configure_media_tools


def ffmpeg(*arguments):
    return subprocess.run(
        [str(MEDIA_TOOLS / 'ffmpeg.exe'), '-hide_banner', '-nostdin', *map(str, arguments)],
        capture_output=True, check=True, timeout=15,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def make_clip(directory, width, height, rotation):
    original = directory / 'upright.mp4'
    ffmpeg('-v', 'error', '-f', 'lavfi', '-i', f'testsrc2=size={width}x{height}:rate=12',
           '-frames:v', 3, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', original)
    if not rotation:
        return original
    rotated = directory / 'rotated.mp4'
    ffmpeg('-v', 'error', '-display_rotation:v:0', rotation,
           '-i', original, '-c', 'copy', rotated)
    return rotated


def check(width, height, rotation, layout):
    configure_media_tools(MEDIA_TOOLS)
    with TemporaryDirectory() as scratch:
        source = make_clip(Path(scratch), width, height, rotation)
        metadata = probe_video(source, stereo_layout=layout)
        decoded = ffmpeg('-v', 'info', '-i', source, '-map', '0:v:0', '-frames:v', 1,
                         '-vf', 'showinfo', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1')
        shape = re.search(rb'\bs:(\d+)x(\d+)\b', decoded.stderr)
        assert shape is not None, decoded.stderr.decode(errors='replace')
        actual = [int(value) for value in shape.groups()]
        assert len(decoded.stdout) == actual[0] * actual[1] * 3
        return dict(probe=[metadata['width'], metadata['height']], decoded=actual)


if __name__ == '__main__':
    width, height, rotation, layout = sys.argv[1:]
    print(json.dumps(check(int(width), int(height), float(rotation), layout)))
