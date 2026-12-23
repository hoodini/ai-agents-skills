import sys, cv2, numpy as np
o, w, c = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); I = [cv2.imread(p) for p in sys.argv[4:]]; h = int(I[0].shape[0] * w / I[0].shape[1]); r = -(-len(I) // c); S = np.zeros((r * h, c * w, 3), np.uint8)
for k, im in enumerate(I): y, x = divmod(k, c); S[y * h:y * h + h, x * w:x * w + w] = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
cv2.imwrite(o, S)
