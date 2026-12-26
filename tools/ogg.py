# blender -b --factory-startup -P ogg.py -- ПАПКА_WAV ПАПКА_OGG : музыка в ogg
import aud, sys, glob, os
a, b = sys.argv[sys.argv.index('--') + 1:]
for f in glob.glob(a + '/m_*.wav'): aud.Sound(f).write(f"{b}/{os.path.basename(f)[:-4]}.ogg", 44100, 2, aud.FORMAT_FLOAT32, aud.CONTAINER_OGG, aud.CODEC_VORBIS, 192000)
