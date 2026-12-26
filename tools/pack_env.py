"""pack_env.py РЕНДЕРЫ art : зал.png (цвет, 1920x1080) и d_зал.png (нормаль x и y, блеск, глубина)."""
import sys, glob, os, numpy as np
from PIL import Image
for f in glob.glob(sys.argv[1] + '/*.png'):
    n = os.path.basename(f)[:-4]; N = np.load(f[:-4] + '_nrm.npy').astype(np.float32); K = np.load(f[:-4] + '_spec.npy').astype(np.float32); e = (N.sum(-1) < .01); N[e] = (.5, .5, 1); z = np.where(e, 1, K[..., 1])
    Image.open(f).convert('RGB').save(f'{sys.argv[2]}/{n}.png'); d = np.dstack([N[..., 0], N[..., 1], K[..., 0], .05 + .95 * z]); Image.fromarray((np.clip(d, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(f'{sys.argv[2]}/d_{n}.png')
