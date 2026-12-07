"""Turn spoken clips (any format ffmpeg reads) into the arcade's voice files.

  python src/tools/make_voice.py FOLDER_OF_CLIPS

Each FOLDER/name.* becomes src/board/voice/name.wav: 8 kHz, 8-bit, with
silence trimmed. Both channels carry the same voice, because the PyGamer
plays a mono file in the left ear only. Needs ffmpeg on the PATH.
The Space Battle clips were spoken by the ElevenLabs "Retro Robot" voice.
"""
import os
import subprocess
import sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "board", "voice")
TRIM = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02"
FILTERS = ",".join((TRIM, "areverse", TRIM, "areverse",      # both ends
                    "highpass=f=150", "lowpass=f=3700",
                    "acompressor=threshold=-20dB:ratio=3:attack=5:release=60",
                    "aresample=8000",
                    "loudnorm=I=-15:TP=-1.5:LRA=7", "aresample=8000"))


def main(folder):
    os.makedirs(OUT, exist_ok=True)
    for name in sorted(os.listdir(folder)):
        stem = os.path.splitext(name)[0]
        out = os.path.join(OUT, stem + ".wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(folder, name),
                        "-af", FILTERS, "-ac", "2", "-ar", "8000", "-c:a", "pcm_u8",
                        "-bitexact", "-map_metadata", "-1", out], check=True)
        print(stem, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
