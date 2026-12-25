"""Etriye Gözü — ön benzetim: tek görüntü ile iki görüntülü 3B kanca açısı ölçümü.

Soru: Kolon etriyesindeki kancanın bükme açısı (90° mi 135° mi) tek bir fotoğraftan güvenilir
okunabilir mi? Aynı anahtar nokta hatasıyla iki görüntüden üçgenleme ne kazandırır?

Geometri (kolon, düşey eksen z): kanca köşesi B, gelen kol üzerinde A = B + 100 mm (kol yönü),
kanca ucu C = B + L * t. İç açı ∠ABC: 90° kanca için 90°, 135° kanca için 45°.
Bükme açısı = 180° - ∠ABC. Kanca, kafesin ön köşelerindeki gerçekçi yönlerde (0/90/180/270° ± 5°,
aynalı) rastgele yerleştirilir.
Kamera: f = 2900 px (4032x3024, ~26 mm eşdeğer ana kamera), kancaya 0,5–1,0 m yatay uzaklık,
yüz normaline göre ±20° yatay sapma, kanca ile kamera arasında -1,2…+1,2 m yükseklik farkı
(3 m'lik kolon boyunca etriyeler). Kamera kancaya bakar (±50 mm nişan hatası).
Ek taban yöntem: tek görüntü + bilinen poz + "kanca yatay düzlemde" varsayımıyla düzleme geri izdüşüm.
İkinci görüntü: kanca çevresinde yatayda 15–30° döndürülmüş konum; poz hatası 0,2° ve 1 mm.
Anahtar nokta (A, B, C) hatası: N(0, σ) piksel, σ ∈ {1, 2, 3, 5}.
Karar eşiği: bükme ≥ 112,5° → "135° kabul".
Kullanım: python3 -I kanca_acisi.py <çıktı.json> [deneme_sayısı]
"""
import sys, json, math
import numpy as np

out_path = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
rng = np.random.default_rng(2026)
F, CX, CY, W, H = 2900.0, 2016.0, 1512.0, 4032, 3024


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def look_at(cam, target):
    z = target - cam
    z = z / np.linalg.norm(z)
    up = np.array([0, 0, 1.0])
    x = np.cross(z, up)
    if np.linalg.norm(x) < 1e-6:
        x = np.array([1.0, 0, 0])
    x = x / np.linalg.norm(x)
    y = np.cross(z, x)
    R = np.vstack([x, y, z])  # dünya -> kamera
    t = -R @ cam
    return R, t


def small_rot(sig_deg):
    a = np.radians(rng.normal(0, sig_deg, 3))
    ax, ay, az = a
    Rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    Ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    return Rx @ Ry @ rotz(az)


def project(R, t, X):
    Xc = (R @ X.T).T + t
    u = F * Xc[:, 0] / Xc[:, 2] + CX
    v = F * Xc[:, 1] / Xc[:, 2] + CY
    return np.stack([u, v], 1), Xc[:, 2]


def P_of(R, t):
    K = np.array([[F, 0, CX], [0, F, CY], [0, 0, 1.0]])
    return K @ np.hstack([R, t[:, None]])


def triangulate(P1, P2, x1, x2):
    A = np.vstack([x1[0] * P1[2] - P1[0], x1[1] * P1[2] - P1[1],
                   x2[0] * P2[2] - P2[0], x2[1] * P2[2] - P2[1]])
    _, _, Vt = np.linalg.svd(A)
    X = Vt[-1]
    return X[:3] / X[3]


def backproject_to_plane(R, t, uv, z0=0.0):
    """Pikseli bilinen pozla yatay düzleme (z = z0) geri izdüşür (tek görüntü + düzlem varsayımı)."""
    Kinv = np.linalg.inv(np.array([[F, 0, CX], [0, F, CY], [0, 0, 1.0]]))
    C = -R.T @ t
    d = R.T @ (Kinv @ np.array([uv[0], uv[1], 1.0]))
    if abs(d[2]) < 1e-9:
        return C + d * 1e3
    lam = (z0 - C[2]) / d[2]
    return C + lam * d


def interior_angle(A, B, C):
    u, v = A - B, C - B
    c = np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v))
    return math.degrees(math.acos(max(-1, min(1, c))))


def hook_points(bend_deg, tail_mm):
    phi = math.radians(180 - bend_deg)  # iç açı
    B = np.zeros(3)
    A = np.array([0.100, 0, 0])
    C = np.array([math.cos(phi), math.sin(phi), 0]) * tail_mm / 1000.0
    psi = math.radians(rng.choice([0, 90, 180, 270]) + rng.uniform(-5, 5))
    Rm = rotz(psi)
    if rng.random() < 0.5:  # ayna
        M = np.diag([1, -1, 1.0])
        A, C = M @ A, M @ C
    return np.stack([Rm @ A, B, Rm @ C])


def camera_pose(dh, dist, azim, target):
    pos = target + np.array([dist * math.sin(azim), -dist * math.cos(azim), dh])
    aim = target + rng.uniform(-0.05, 0.05, 3)
    return look_at(pos, aim), pos


results = {'assumptions': __doc__, 'N': N, 'by_sigma': {}, 'single_by_elev': {}}
for sigma in (1, 2, 3, 5):
    rec = {'rect_pred': [], 'single_err': [], 'two_err': [], 'two_len_err': [], 'true': [], 'single_pred': [], 'two_pred': [],
           'elev': [], 'in_frame': []}
    for i in range(N):
        bend = 90.0 if rng.random() < 0.5 else 135.0
        tail = rng.uniform(60, 120)
        X = hook_points(bend, tail)
        target = X[1]
        dh = rng.uniform(-1.2, 1.2)
        dist = rng.uniform(0.5, 1.0)
        azim = math.radians(rng.uniform(-20, 20))
        (R1, t1), pos1 = camera_pose(dh, dist, azim, target)
        beta = math.radians(rng.uniform(15, 30)) * (1 if rng.random() < 0.5 else -1)
        (R2, t2), pos2 = camera_pose(dh + rng.uniform(-0.1, 0.1), dist * rng.uniform(0.9, 1.1), azim + beta, target)
        x1, z1 = project(R1, t1, X)
        x2, z2 = project(R2, t2, X)
        ok = (z1 > 0).all() and (z2 > 0).all() and (x1[:, 0] > 0).all() and (x1[:, 0] < W).all() \
            and (x1[:, 1] > 0).all() and (x1[:, 1] < H).all()
        n1 = x1 + rng.normal(0, sigma, x1.shape)
        n2 = x2 + rng.normal(0, sigma, x2.shape)
        # tek görüntü: görüntü düzleminde açı
        b_single = 180 - interior_angle(np.r_[n1[0], 0], np.r_[n1[1], 0], np.r_[n1[2], 0])
        # iki görüntü: gürültülü pozlarla üçgenleme
        dR1, dR2 = small_rot(0.2), small_rot(0.2)
        P1 = P_of(dR1 @ R1, t1 + rng.normal(0, 0.001, 3))
        P2 = P_of(dR2 @ R2, t2 + rng.normal(0, 0.001, 3))
        Xh = np.stack([triangulate(P1, P2, n1[k], n2[k]) for k in range(3)])
        b_two = 180 - interior_angle(*Xh)
        # tek görüntü + bilinen poz + "kanca yatay düzlemde" varsayımı (düzleme geri izdüşüm)
        Rn1 = dR1 @ R1
        tn1 = t1 + rng.normal(0, 0.001, 3)
        Xr = np.stack([backproject_to_plane(Rn1, tn1, n1[k], 0.0) for k in range(3)])
        b_rect = 180 - interior_angle(*Xr)
        rec['rect_pred'].append(b_rect)
        len_err = (np.linalg.norm(Xh[2] - Xh[1]) - np.linalg.norm(X[2] - X[1])) * 1000
        elev = math.degrees(math.atan2(abs(dh), dist))
        rec['single_err'].append(b_single - bend)
        rec['two_err'].append(b_two - bend)
        rec['two_len_err'].append(len_err)
        rec['true'].append(bend)
        rec['single_pred'].append(b_single)
        rec['two_pred'].append(b_two)
        rec['elev'].append(elev)
        rec['in_frame'].append(bool(ok))
    a = {k: np.array(v) for k, v in rec.items()}
    m = a['in_frame']
    t90, t135 = (a['true'] == 90) & m, (a['true'] == 135) & m
    thr = 112.5
    out = {
        'n_used': int(m.sum()),
        'single_FA_90_as_135': float(np.mean(a['single_pred'][t90] >= thr)),
        'single_FR_135_as_90': float(np.mean(a['single_pred'][t135] < thr)),
        'single_abs_err_mean': float(np.mean(np.abs(a['single_err'][m]))),
        'single_abs_err_p95': float(np.percentile(np.abs(a['single_err'][m]), 95)),
        'rect_FA_90_as_135': float(np.mean(a['rect_pred'][t90] >= thr)),
        'rect_FR_135_as_90': float(np.mean(a['rect_pred'][t135] < thr)),
        'rect_abs_err_mean': float(np.mean(np.abs(a['rect_pred'][m] - a['true'][m]))),
        'two_FA_90_as_135': float(np.mean(a['two_pred'][t90] >= thr)),
        'two_FR_135_as_90': float(np.mean(a['two_pred'][t135] < thr)),
        'two_abs_err_mean': float(np.mean(np.abs(a['two_err'][m]))),
        'two_abs_err_p95': float(np.percentile(np.abs(a['two_err'][m]), 95)),
        'two_len_abs_err_mean_mm': float(np.mean(np.abs(a['two_len_err'][m]))),
        'two_len_abs_err_p95_mm': float(np.percentile(np.abs(a['two_len_err'][m]), 95)),
    }
    results['by_sigma'][str(sigma)] = out
    if sigma == 2:
        bins = [0, 10, 20, 30, 45, 70]
        for lo, hi in zip(bins[:-1], bins[1:]):
            sel = m & (a['elev'] >= lo) & (a['elev'] < hi)
            s90, s135 = sel & (a['true'] == 90), sel & (a['true'] == 135)
            results['single_by_elev'][f'{lo}-{hi}'] = {
                'n': int(sel.sum()),
                'single_FA': float(np.mean(a['single_pred'][s90] >= thr)) if s90.any() else None,
                'single_FR': float(np.mean(a['single_pred'][s135] < thr)) if s135.any() else None,
                'single_abs_err_mean': float(np.mean(np.abs(a['single_err'][sel]))),
                'two_abs_err_mean': float(np.mean(np.abs(a['two_err'][sel]))),
                'rect_FA': float(np.mean(a['rect_pred'][s90] >= thr)) if s90.any() else None,
                'rect_abs_err_mean': float(np.mean(np.abs(a['rect_pred'][sel] - a['true'][sel]))),
                'two_FA': float(np.mean(a['two_pred'][s90] >= thr)) if s90.any() else None}
        np.savez_compressed(out_path.replace('.json', '_sigma2.npz'), **{k: v for k, v in a.items()})
    print('sigma', sigma, json.dumps(out), flush=True)
json.dump(results, open(out_path, 'w'), indent=1)
print(json.dumps(results['single_by_elev'], indent=1))
