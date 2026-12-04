import subprocess, wave, os
import numpy as np
import skia

W, H, FPS = 1080, 1920, 30
SR = 44100
_FP = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_B = skia.Typeface.MakeFromFile(_FP) if os.path.exists(_FP) else skia.Typeface('DejaVu Sans', skia.FontStyle.Bold())


def text(canvas, s, x, y, size, color=0xFFFFFFFF, align='center', stroke=0, max_w=W - 90):
    font = skia.Font(FONT_B, size)
    w = font.measureText(s)
    if w > max_w:
        size = size * max_w / w; font = skia.Font(FONT_B, size); w = font.measureText(s)
        stroke = stroke * max_w / max(w, 1) if stroke else 0
    blob = skia.TextBlob.MakeFromString(s, font)
    if align == 'center':
        x -= w / 2
    if stroke:
        p = skia.Paint(AntiAlias=True, Color=0xFF000000, Style=skia.Paint.kStroke_Style,
                       StrokeWidth=stroke, StrokeJoin=skia.Paint.kRound_Join)
        canvas.drawTextBlob(blob, x, y, p)
    canvas.drawTextBlob(blob, x, y, skia.Paint(AntiAlias=True, Color=color))


def open_writer(path):
    return subprocess.Popen(
        ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba',
         '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast',
         '-crf', '20', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)


def frame_bytes(surface):
    return surface.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes()


def pluck(freq, dur=0.6, amp=0.3, bright=1.0):
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-t * 7) * np.minimum(1, t * 400)
    s = (np.sin(2 * np.pi * freq * t) + 0.35 * bright * np.sin(4 * np.pi * freq * t)
         + 0.12 * bright * np.sin(6 * np.pi * freq * t))
    return amp * env * s


def write_wav(path, buf):
    buf = buf / max(1e-9, np.abs(buf).max()) * 0.85
    pcm = (buf * 32767).astype(np.int16)
    with wave.open(path, 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes(pcm.tobytes())


def mux(video, audio, out):
    tmp = out[:-4] + '.mux.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', video, '-i', audio, '-map', '0:v',
                    '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', tmp],
                   check=True)
    os.replace(tmp, out)


# C major pentatonic melody steps (original, not a known song)
PENTA = [261.6, 293.7, 329.6, 392.0, 440.0, 523.3, 587.3, 659.3, 784.0, 880.0]
MELODY = [0, 2, 4, 3, 5, 4, 6, 5, 7, 6, 4, 5, 3, 4, 2, 3, 1, 2, 0, 4]
