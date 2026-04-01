"""
utils/icon_gen.py
UltraCompressor v3.0 - 멀티사이즈 아이콘 자동 생성
Pillow(PIL) 가 설치되어 있으면 assets/icon.ico 를 생성합니다.
없어도 프로그램 동작에는 영향 없습니다.
"""

import sys
import os
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def _draw_icon(size: int):
    """
    크기별 아이콘 이미지 생성 (번개 모양 + 파란 배경)
    PIL Image 객체 반환
    """
    from PIL import Image, ImageDraw, ImageFont

    # 배경색 #0d1117, 강조색 #58a6ff (파랑), 번개색 #f0c020 (금색)
    img  = Image.new("RGBA", (size, size), (13, 17, 23, 255))
    draw = ImageDraw.Draw(img)

    # ── 둥근 사각형 배경 ────────────────────────────────────────
    r = max(2, size // 8)
    draw.rounded_rectangle([0, 0, size - 1, size - 1],
                            radius=r,
                            fill=(28, 33, 40, 255),
                            outline=(88, 166, 255, 200),
                            width=max(1, size // 32))

    # ── 번개 ⚡ 폴리곤 ─────────────────────────────────────────
    # 좌표는 0~1 정규화 → size 스케일
    def pt(x, y):
        return (int(x * size), int(y * size))

    bolt = [
        pt(0.58, 0.08),   # 상단 오른쪽
        pt(0.32, 0.50),   # 중간 왼쪽
        pt(0.50, 0.50),   # 중간 오른쪽
        pt(0.42, 0.92),   # 하단 왼쪽
        pt(0.68, 0.48),   # 중간 오른쪽
        pt(0.50, 0.48),   # 중간 왼쪽
    ]
    draw.polygon(bolt, fill=(240, 192, 32, 255))  # 금색 번개

    # 크기가 충분히 크면 "UC" 텍스트 추가
    if size >= 64:
        try:
            font = ImageFont.truetype("arial.ttf", max(8, size // 6))
        except Exception:
            font = ImageFont.load_default()
        # 작은 버전 텍스트는 생략 (48 이하)

    return img


def generate_ico(force: bool = False) -> bool:
    """
    assets/icon.ico 생성
    force=True 이면 기존 파일을 덮어씀
    """
    try:
        from PIL import Image
    except ImportError:
        print("[icon_gen] Pillow 미설치 → 아이콘 생성 건너뜀")
        print("           pip install Pillow  으로 설치하면 아이콘이 생성됩니다.")
        return False

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    ico_path = ASSETS_DIR / "icon.ico"

    if ico_path.exists() and not force:
        print(f"[icon_gen] 이미 존재함 → {ico_path}")
        return True

    sizes = [16, 24, 32, 48, 64, 128, 256]
    images = []
    for s in sizes:
        try:
            img = _draw_icon(s)
            images.append(img)
        except Exception as e:
            print(f"[icon_gen] 크기 {s} 생성 실패: {e}")

    if not images:
        print("[icon_gen] 이미지 생성 실패")
        return False

    try:
        images[0].save(
            ico_path,
            format="ICO",
            sizes=[(s, s) for s in sizes[:len(images)]],
            append_images=images[1:]
        )
        print(f"[icon_gen] ✅ 아이콘 생성 완료: {ico_path}")
        return True
    except Exception as e:
        print(f"[icon_gen] 저장 실패: {e}")
        return False


def generate_png_fallback() -> bool:
    """
    ICO 생성이 불가할 때 PNG 폴백
    assets/icon.png 를 생성하고 assets/icon.ico 로 복사
    """
    try:
        from PIL import Image
        ASSETS_DIR.mkdir(parents=True, exist_ok=True)
        img = _draw_icon(256)
        png_path = ASSETS_DIR / "icon.png"
        img.save(png_path, format="PNG")
        print(f"[icon_gen] PNG 생성: {png_path}")
        return True
    except ImportError:
        return False
    except Exception as e:
        print(f"[icon_gen] PNG 생성 실패: {e}")
        return False


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="UltraCompressor 아이콘 생성")
    parser.add_argument("--force", action="store_true", help="기존 파일 덮어쓰기")
    parser.add_argument("--png",   action="store_true", help="PNG 폴백 생성")
    args = parser.parse_args()

    if args.png:
        generate_png_fallback()
    else:
        if not generate_ico(force=args.force):
            generate_png_fallback()
