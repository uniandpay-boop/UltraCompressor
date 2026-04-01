"""
UltraCompressor v3.0 - 체크섬 검증
CRC32 / MD5 / SHA-1 / SHA-256 / SHA-512
"""

import os
import zlib
import hashlib
from pathlib import Path
from typing import Dict, Optional, Callable
import logging

logger = logging.getLogger(__name__)

CHUNK_SIZE = 64 * 1024  # 64 KB


class ChecksumVerifier:

    def __init__(self, progress_callback: Optional[Callable] = None):
        self._progress_cb = progress_callback

    def compute(self, path: str, algorithms: Optional[list] = None) -> Dict[str, str]:
        """
        파일 체크섬 계산

        algorithms: ["crc32", "md5", "sha1", "sha256", "sha512"]
        반환: {"crc32": "...", "md5": "...", "sha256": "..."}
        """
        if algorithms is None:
            algorithms = ["crc32", "md5", "sha256"]

        p    = Path(path)
        size = p.stat().st_size

        crc32_val = 0
        hashers   = {}

        alg_lower = [a.lower() for a in algorithms]
        if "md5"    in alg_lower: hashers["md5"]    = hashlib.md5()
        if "sha1"   in alg_lower: hashers["sha1"]   = hashlib.sha1()
        if "sha256" in alg_lower: hashers["sha256"] = hashlib.sha256()
        if "sha512" in alg_lower: hashers["sha512"] = hashlib.sha512()

        processed = 0
        with open(p, 'rb') as f:
            while True:
                chunk = f.read(CHUNK_SIZE)
                if not chunk:
                    break
                if "crc32" in alg_lower:
                    crc32_val = zlib.crc32(chunk, crc32_val)
                for h in hashers.values():
                    h.update(chunk)
                processed += len(chunk)
                if self._progress_cb and size > 0:
                    self._progress_cb(processed, size)

        result: Dict[str, str] = {}
        if "crc32" in alg_lower:
            result["crc32"] = f"{crc32_val & 0xFFFFFFFF:08X}"
        for name, h in hashers.items():
            result[name] = h.hexdigest()

        return result

    def verify_file(
        self,
        path: str,
        expected: Dict[str, str],
    ) -> Dict[str, bool]:
        """
        파일 체크섬 검증

        expected: {"sha256": "abc123...", ...}
        반환: {"sha256": True/False, ...}
        """
        computed = self.compute(path, list(expected.keys()))
        return {
            alg: (computed.get(alg, "").upper() == val.upper())
            for alg, val in expected.items()
        }

    def compute_batch(
        self,
        paths: list,
        algorithms: Optional[list] = None,
    ) -> Dict[str, Dict[str, str]]:
        """다중 파일 체크섬 일괄 계산"""
        results = {}
        for path in paths:
            try:
                results[path] = self.compute(path, algorithms)
            except Exception as e:
                results[path] = {"error": str(e)}
        return results

    def generate_report(
        self,
        paths: list,
        algorithms: Optional[list] = None,
        output_file: Optional[str] = None,
    ) -> str:
        """체크섬 리포트 생성"""
        if algorithms is None:
            algorithms = ["crc32", "md5", "sha256"]

        lines = ["=" * 70,
                 "UltraCompressor v3.0 체크섬 리포트",
                 "=" * 70, ""]

        for path in paths:
            p    = Path(path)
            size = p.stat().st_size if p.exists() else 0
            lines.append(f"파일: {p.name}")
            lines.append(f"크기: {size:,} 바이트")
            try:
                checksums = self.compute(path, algorithms)
                for alg, val in checksums.items():
                    lines.append(f"  {alg.upper():8s}: {val}")
            except Exception as e:
                lines.append(f"  오류: {e}")
            lines.append("")

        report = "\n".join(lines)
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(report)
        return report


def quick_sha256(path: str) -> str:
    """빠른 SHA256 계산"""
    return ChecksumVerifier().compute(path, ["sha256"])["sha256"]


def quick_crc32(path: str) -> str:
    """빠른 CRC32 계산"""
    return ChecksumVerifier().compute(path, ["crc32"])["crc32"]
