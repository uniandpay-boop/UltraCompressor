"""
UltraCompressor v3.0 - AI 파일 분석기
- Shannon 엔트로피 기반 파일 타입 분류
- 이미 압축된 파일 감지 (JPG/MP4 등 → STORE 모드)
- 최적 알고리즘 자동 추천
- 매직 바이트 파일 타입 감지
"""

import os
import math
import struct
import mmap
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

SAMPLE_SIZE = 65536  # 64 KB 샘플로 분석


@dataclass
class FileAnalysis:
    path: str
    size: int
    file_type: str           # "text", "binary", "compressed", "media", "executable", "archive"
    extension: str
    entropy: float           # 0~8 (8이면 완전 랜덤)
    is_already_compressed: bool
    recommended_algorithm: str
    recommended_level: int
    estimated_ratio: float   # 예상 압축률 0~1 (1=100% 절감)
    reason: str


# ─── 이미 압축된 포맷 ────────────────────────────────────────
COMPRESSED_EXTENSIONS = {
    # 이미지
    '.jpg', '.jpeg', '.png', '.gif', '.webp', '.avif', '.heic',
    '.tiff',
    # 비디오
    '.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv', '.webm',
    '.m4v', '.3gp', '.ts', '.mts',
    # 오디오
    '.mp3', '.aac', '.ogg', '.flac', '.opus', '.wma', '.m4a',
    # 압축
    '.zip', '.7z', '.rar', '.gz', '.bz2', '.xz', '.zst',
    '.lz4', '.lzma', '.br',
    # 미디어/문서
    '.docx', '.xlsx', '.pptx', '.epub', '.apk', '.ipa',
    '.jar', '.war',
    # 기타
    '.pdf',  # 대부분 이미 압축됨
}

# 텍스트/소스코드 포맷 (최고 압축률 기대)
TEXT_EXTENSIONS = {
    '.txt', '.log', '.csv', '.json', '.xml', '.html', '.htm',
    '.css', '.js', '.ts', '.jsx', '.tsx', '.py', '.java', '.c',
    '.cpp', '.h', '.hpp', '.cs', '.php', '.rb', '.go', '.rs',
    '.swift', '.kt', '.scala', '.r', '.sql', '.md', '.rst',
    '.yaml', '.yml', '.toml', '.ini', '.cfg', '.conf',
    '.sh', '.bat', '.ps1', '.pl', '.lua', '.vim',
}

# 매직 바이트 → 파일 타입
MAGIC_SIGNATURES = {
    b'\xff\xd8\xff':              "jpeg",
    b'\x89PNG\r\n\x1a\n':        "png",
    b'GIF8':                      "gif",
    b'RIFF':                      "riff",  # WAV/AVI
    b'\x00\x00\x00\x18ftyp':     "mp4",
    b'\x1a\x45\xdf\xa3':         "mkv",
    b'PK\x03\x04':               "zip",
    b'Rar!\x1a\x07':             "rar",
    b'7z\xbc\xaf\'\x1c':         "7z",
    b'\x1f\x8b':                  "gzip",
    b'BZh':                       "bz2",
    b'\xfd7zXZ\x00':             "xz",
    b'\x28\xb5\x2f\xfd':         "zstd",
    b'MZ':                        "exe/dll",
    b'\x7fELF':                   "elf",
    b'%PDF':                      "pdf",
    b'\xd0\xcf\x11\xe0':         "ole",   # DOC/XLS/PPT
    b'\x50\x4b\x05\x06':         "zip_empty",
    b'\x25\x50\x44\x46':         "pdf",
    b'SQLite':                    "sqlite",
}


class FileAnalyzer:
    """AI 기반 파일 분석 및 최적 압축 설정 추천"""

    def analyze(self, path: str) -> FileAnalysis:
        """단일 파일 분석"""
        p    = Path(path)
        size = p.stat().st_size if p.exists() else 0
        ext  = p.suffix.lower()

        # 빈 파일
        if size == 0:
            return FileAnalysis(
                path=path, size=0, file_type="empty", extension=ext,
                entropy=0.0, is_already_compressed=False,
                recommended_algorithm="store", recommended_level=1,
                estimated_ratio=0.0, reason="빈 파일 → STORE 모드",
            )

        sample  = self._read_sample(p, size)
        entropy = self._shannon_entropy(sample)
        magic   = self._detect_magic(sample)
        ftype   = self._classify(ext, entropy, magic)
        already = ftype in ("compressed", "media") or ext in COMPRESSED_EXTENSIONS

        alg, lvl, ratio, reason = self._recommend(ftype, entropy, size, ext, already)

        return FileAnalysis(
            path=path, size=size, file_type=ftype, extension=ext,
            entropy=round(entropy, 3),
            is_already_compressed=already,
            recommended_algorithm=alg,
            recommended_level=lvl,
            estimated_ratio=round(ratio, 3),
            reason=reason,
        )

    def analyze_batch(self, paths: List[str]) -> List[FileAnalysis]:
        """다중 파일 분석"""
        return [self.analyze(p) for p in paths]

    def recommend_for_files(self, paths: List[str]) -> dict:
        """파일 목록 전체에 대한 최적 설정 추천"""
        analyses = self.analyze_batch(paths)
        if not analyses:
            return {"algorithm": "auto", "level": 19, "solid": False}

        # 이미 압축된 파일 비율
        compressed_ratio = sum(1 for a in analyses if a.is_already_compressed) / len(analyses)
        # 평균 엔트로피
        avg_entropy = sum(a.entropy for a in analyses) / len(analyses)
        # 텍스트 파일 비율
        text_ratio = sum(1 for a in analyses if a.file_type == "text") / len(analyses)

        # 전략 결정
        if compressed_ratio > 0.7:
            alg, lvl, solid = "store", 1, False
            note = "대부분 이미 압축된 파일 → STORE 모드"
        elif text_ratio > 0.5:
            alg, lvl, solid = "zstd", 19, True
            note = "텍스트/소스코드 중심 → Zstd+솔리드 최적"
        elif avg_entropy < 5.0:
            alg, lvl, solid = "lzma", 9, True
            note = "낮은 엔트로피 → LZMA2 Ultra+솔리드"
        else:
            alg, lvl, solid = "zstd", 15, False
            note = "혼합 파일 → Zstd 균형 모드"

        return {
            "algorithm": alg, "level": lvl, "solid": solid,
            "note": note,
            "details": [
                {"path": a.path, "type": a.file_type,
                 "entropy": a.entropy, "recommended": a.recommended_algorithm}
                for a in analyses
            ],
        }

    # ── 내부 메서드 ─────────────────────────────────────────
    def _read_sample(self, p: Path, size: int) -> bytes:
        """최대 SAMPLE_SIZE 바이트 읽기 (mmap 활용)"""
        read_size = min(size, SAMPLE_SIZE)
        try:
            with open(p, 'rb') as f:
                if size > SAMPLE_SIZE * 2:
                    # 앞 1/3 + 중간 1/3 + 끝 1/3 샘플링
                    third = read_size // 3
                    s1 = f.read(third)
                    f.seek(size // 2)
                    s2 = f.read(third)
                    f.seek(max(0, size - third))
                    s3 = f.read(third)
                    return s1 + s2 + s3
                return f.read(read_size)
        except Exception:
            return b""

    @staticmethod
    def _shannon_entropy(data: bytes) -> float:
        """Shannon 엔트로피 계산 (0~8)"""
        if not data:
            return 0.0
        freq = [0] * 256
        for b in data:
            freq[b] += 1
        n = len(data)
        return -sum(
            (f / n) * math.log2(f / n)
            for f in freq if f > 0
        )

    @staticmethod
    def _detect_magic(sample: bytes) -> Optional[str]:
        """매직 바이트로 파일 타입 감지"""
        for magic, ftype in MAGIC_SIGNATURES.items():
            if sample.startswith(magic):
                return ftype
        return None

    @staticmethod
    def _classify(ext: str, entropy: float, magic: Optional[str]) -> str:
        """파일 타입 분류"""
        if magic in ("zip", "rar", "7z", "gzip", "bz2", "xz", "zstd"):
            return "compressed"
        if magic in ("jpeg", "png", "gif", "mp4", "mkv"):
            return "media"
        if magic in ("exe/dll", "elf"):
            return "executable"
        if ext in COMPRESSED_EXTENSIONS:
            return "compressed"
        if ext in TEXT_EXTENSIONS:
            return "text"
        if entropy > 7.2:
            return "compressed"   # 높은 엔트로피 = 이미 압축됨
        if entropy < 3.5:
            return "text"
        return "binary"

    @staticmethod
    def _recommend(
        ftype: str, entropy: float, size: int, ext: str, already: bool
    ) -> Tuple[str, int, float, str]:
        """알고리즘/레벨/예상 압축률/이유 반환"""
        if already or entropy > 7.2:
            return ("store", 1, 0.02,
                    f"이미 압축된 포맷 ({ext}) → STORE (불필요한 재압축 방지)")

        if ftype == "text":
            if size > 100 * 1024 * 1024:  # 100 MB+
                return ("zstd", 19, 0.70,
                        "대용량 텍스트 → Zstd Lv19 (속도/압축 균형)")
            return ("lzma", 9, 0.78,
                    "텍스트/소스코드 → LZMA2 Ultra (최고 압축률)")

        if ftype == "executable":
            return ("zstd", 15, 0.45,
                    "실행 파일 → Zstd Lv15 (적당한 압축)")

        if ftype == "binary":
            if entropy < 5.0:
                return ("lzma", 9, 0.55,
                        "바이너리 (낮은 엔트로피) → LZMA2 Ultra")
            return ("zstd", 19, 0.35,
                    "바이너리 → Zstd Lv19 (속도 우선)")

        # 기본
        return ("zstd", 19, 0.40, "기본 → Zstd Lv19")


def analyze_file(path: str) -> FileAnalysis:
    """편의 함수"""
    return FileAnalyzer().analyze(path)


def get_optimal_settings(paths: List[str]) -> dict:
    """파일 목록 최적 설정 반환"""
    return FileAnalyzer().recommend_for_files(paths)
