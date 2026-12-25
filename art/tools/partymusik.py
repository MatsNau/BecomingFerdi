"""Schneidet die Partymusik zu (braucht imageio-ffmpeg): Refrain 1 bis Refrain 2, 32 Takte, laeuft als Schleife.
  python art/tools/partymusik.py "<Pfad zum Song.mp3>"   -> public/musik/party.mp3"""
import os, subprocess, sys
import imageio_ffmpeg

START, BPM, TAKTE = 43.45, 115.3, 32      # Start in Sekunden, kurz vor dem ersten Schlag
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "public", "musik", "party.mp3")
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-ss", str(START), "-t", "%.3f" % (TAKTE * 4 * 60 / BPM + 0.3),
                "-i", sys.argv[1], "-map", "0:a", "-map_metadata", "-1", "-af", "volume=-3dB", "-ac", "1", "-ar", "44100", "-b:a", "96k", out], check=True)
print(os.path.getsize(out) // 1024, "kB")
