"""Small test runner to execute image comparison helpers in a controlled way.
This script imports required libraries, defines safe wrappers around the
functions in the notebook, and runs them on two images in `uploads/`.

Run:
    python run_tests.py

It prints clear error messages and saves diff images when differences are found.
"""

from PIL import Image, ImageChops
import cv2
import numpy as np
import math
from skimage.metrics import structural_similarity as ssim
import os

IMG1 = 'test/tungtung.jpg'
IMG2 = 'test/tungtungen.png'


def safe_open(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")
    return Image.open(path)


def bandingkan_gambar(gambar1_path, gambar2_path):
    try:
        img1 = safe_open(gambar1_path)
        img2 = safe_open(gambar2_path)
    except Exception as e:
        print(f"Error opening images: {e}")
        return False

    if img1.size != img2.size:
        print("Ukuran gambar berbeda")
        return False

    diff = ImageChops.difference(img1, img2)
    if diff.getbbox():
        print("Gambar berbeda")
        diff_path = 'diff.png'
        diff.save(diff_path)
        print(f"Perbedaan disimpan di {diff_path}")
        return False
    else:
        print("Gambar identik")
        return True


def bandingkan_ssim(gambar1_path, gambar2_path):
    if not os.path.exists(gambar1_path) or not os.path.exists(gambar2_path):
        print("File gambar tidak ditemukan untuk SSIM")
        return None
    img1 = cv2.imread(gambar1_path, cv2.IMREAD_GRAYSCALE)
    img2 = cv2.imread(gambar2_path, cv2.IMREAD_GRAYSCALE)
    if img1 is None or img2 is None:
        print("Gagal membaca gambar dengan cv2 (None). Cek path dan format gambar.")
        return None
    ssim_score, diff = ssim(img1, img2, full=True)
    print(f"Skor SSIM: {ssim_score:.4f}")
    return ssim_score


def bandingkan_histogram(g1, g2):
    if not os.path.exists(g1) or not os.path.exists(g2):
        print("File gambar tidak ditemukan untuk histogram")
        return None
    img1 = cv2.imread(g1)
    img2 = cv2.imread(g2)
    if img1 is None or img2 is None:
        print("Gagal membaca gambar dengan cv2 (None). Cek path dan format gambar.")
        return None
    hist1 = cv2.calcHist([img1], [0], None, [256], [0, 256])
    hist2 = cv2.calcHist([img2], [0], None, [256], [0, 256])
    similarity = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
    print(f"Korelasi Histogram: {similarity:.4f}")
    return similarity


def compare_images_mse_psnr(p1, p2):
    try:
        img1 = safe_open(p1).convert('RGB')
        img2 = safe_open(p2).convert('RGB')
    except Exception as e:
        print(f"Error opening images for MSE/PSNR: {e}")
        return None
    np1 = np.array(img1)
    np2 = np.array(img2)
    if np1.shape != np2.shape:
        print("Ukuran gambar berbeda, tidak bisa dibandingkan MSE/PSNR")
        return None
    err = np.mean((np1 - np2) ** 2)
    if err == 0:
        psnr_val = float('inf')
    else:
        psnr_val = 20 * math.log10(255.0 / math.sqrt(err))
    print(f"MSE: {err:.4f}")
    print(f"PSNR: {psnr_val:.2f} dB")
    return err, psnr_val


if __name__ == '__main__':
    print('Running image tests on:')
    print('  IMG1 =', IMG1)
    print('  IMG2 =', IMG2)
    print('\n1) bandingkan_gambar')
    bandingkan_gambar(IMG1, IMG2)
    print('\n2) bandingkan_ssim')
    bandingkan_ssim(IMG1, IMG2)
    print('\n3) bandingkan_histogram')
    bandingkan_histogram(IMG1, IMG2)
    print('\n4) compare_images_mse_psnr')
    compare_images_mse_psnr(IMG1, IMG2)
