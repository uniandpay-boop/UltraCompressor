"""
UltraCompressor v3.0 - 멀티포맷 압축 해제 엔진
지원: ZIP, 7Z, RAR, TAR, GZ, BZ2, XZ, ZSTD, ALZ, EGG, ULTZ
선택적 파일 추출 지원
"""

import os
import io
import zipfile
import tarfile
import gzip
import bz2
import lzma
import shutil
from pathlib import Path
from typing import Optional, List, Dict, Callable, Any
import logging

logger = logging.getLogger(__name__)

# 선택적 의존성
try:
    import py7zr
    HAS_7Z = True
except ImportError:
    HAS_7Z = False

try:
    import rarfile
    HAS_RAR = True
except ImportError:
    HAS_RAR = False

try:
    import zstandard as zstd
    HAS_ZSTD = True
except ImportError:
    HAS_ZSTD = False

# ALZ/EGG: 내부 구현 (외부 라이브러리 불필요)
try:
    import unalz
    HAS_UNALZ = True
except ImportError:
    HAS_UNALZ = False


class ExtractionResult:
    def __init__(self, success: bool, output_dir: str, files: List[str],
                 error: Optional[str] = None):
        self.success    = success
        self.output_dir = output_dir
        self.files      = files
        self.error      = error
        self.file_count = len(files)


class ArchiveInfo:
    """아카이브 메타정보"""
    def __init__(self, path: str, fmt: str, entries: List[Dict]):
        self.path      = path
        self.format    = fmt
        self.entries   = entries   # [{"name":str, "size":int, "is_dir":bool}]
        self.file_count = sum(1 for e in entries if not e.get("is_dir", False))
        self.total_size = sum(e.get("size", 0) for e in entries)


class MultiFormatExtractor:
    """
    멀티포맷 압축 해제기
    지원: ZIP, 7Z, RAR, TAR, GZ, BZ2, XZ, ZSTD, ALZ, EGG, ULTZ
    """

    def __init__(self, progress_callback: Optional[Callable] = None):
        self._progress_cb = progress_callback
        self._cancel      = False

    def cancel(self):
        self._cancel = True

    def get_format(self, path: str) -> str:
        """파일 포맷 감지 (확장자 + 매직 바이트)"""
        p   = Path(path)
        ext = p.suffix.lower()

        # 매직 바이트 우선
        try:
            with open(p, 'rb') as f:
                magic = f.read(8)
        except Exception:
            magic = b""

        if magic.startswith(b'PK\x03\x04') or magic.startswith(b'PK\x05\x06'):
            return "zip"
        if magic.startswith(b'Rar!\x1a\x07'):
            return "rar"
        if magic.startswith(b'7z\xbc\xaf\'\x1c'):
            return "7z"
        if magic.startswith(b'\x1f\x8b'):
            return "gz"
        if magic.startswith(b'BZh'):
            return "bz2"
        if magic.startswith(b'\xfd7zXZ\x00'):
            return "xz"
        if magic.startswith(b'\x28\xb5\x2f\xfd'):
            return "zstd"
        if magic.startswith(b'ULTZ'):
            return "ultz"
        if magic.startswith(b'ALZ\x01'):
            return "alz"

        # 확장자 기반
        ext_map = {
            ".zip": "zip", ".jar": "zip", ".apk": "zip",
            ".docx": "zip", ".xlsx": "zip", ".pptx": "zip",
            ".rar": "rar",
            ".7z": "7z",
            ".tar": "tar",
            ".gz": "gz", ".tgz": "tgz",
            ".bz2": "bz2", ".tbz2": "tbz2",
            ".xz": "xz", ".txz": "txz",
            ".zst": "zstd", ".zstd": "zstd",
            ".lzma": "lzma",
            ".ultz": "ultz",
            ".alz": "alz",
            ".egg": "egg",
            ".lz4": "lz4",
        }
        return ext_map.get(ext, "unknown")

    def list_archive(
        self,
        path: str,
        password: Optional[bytes] = None,
    ) -> ArchiveInfo:
        """아카이브 내용 목록 조회"""
        fmt = self.get_format(path)
        try:
            if fmt == "zip":
                return self._list_zip(path, password)
            elif fmt == "7z":
                return self._list_7z(path, password)
            elif fmt == "rar":
                return self._list_rar(path, password)
            elif fmt in ("tar", "tgz", "tbz2", "txz"):
                return self._list_tar(path, fmt)
            elif fmt in ("gz", "bz2", "xz", "lzma", "zstd"):
                return self._list_single(path, fmt)
            elif fmt == "ultz":
                return self._list_ultz(path, password)
            elif fmt in ("alz", "egg"):
                return self._list_alz_egg(path, fmt)
            else:
                return ArchiveInfo(path, "unknown", [])
        except Exception as e:
            logger.warning(f"목록 조회 실패 {path}: {e}")
            return ArchiveInfo(path, fmt,
                               [{"name": f"⚠ 오류: {e}", "size": 0}])

    def extract(
        self,
        archive_path: str,
        output_dir: str,
        password: Optional[bytes] = None,
        selected_files: Optional[List[str]] = None,
        progress_callback: Optional[Callable] = None,
    ) -> ExtractionResult:
        """압축 해제 메인 함수"""
        self._cancel = False
        if progress_callback:
            self._progress_cb = progress_callback

        fmt = self.get_format(archive_path)
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)

        try:
            if fmt == "zip":
                return self._extract_zip(archive_path, out, password, selected_files)
            elif fmt == "7z":
                return self._extract_7z(archive_path, out, password, selected_files)
            elif fmt == "rar":
                return self._extract_rar(archive_path, out, password, selected_files)
            elif fmt in ("tar", "tgz", "tbz2", "txz"):
                return self._extract_tar(archive_path, out, fmt, selected_files)
            elif fmt == "gz":
                return self._extract_gz(archive_path, out)
            elif fmt == "bz2":
                return self._extract_bz2(archive_path, out)
            elif fmt in ("xz", "lzma"):
                return self._extract_xz(archive_path, out)
            elif fmt == "zstd":
                return self._extract_zstd(archive_path, out)
            elif fmt == "ultz":
                return self._extract_ultz(archive_path, out, password, selected_files)
            elif fmt in ("alz", "egg"):
                return self._extract_alz_egg(archive_path, out, fmt)
            else:
                return ExtractionResult(False, str(out), [],
                                        f"미지원 포맷: {fmt}")
        except Exception as e:
            logger.exception(f"압축 해제 실패: {archive_path}")
            return ExtractionResult(False, str(out), [], str(e))

    # ── ZIP ─────────────────────────────────────────────────
    def _list_zip(self, path, password) -> ArchiveInfo:
        entries = []
        pwd = password if password else None
        with zipfile.ZipFile(path, 'r') as zf:
            for info in zf.infolist():
                entries.append({
                    "name"  : info.filename,
                    "size"  : info.file_size,
                    "is_dir": info.filename.endswith('/'),
                    "crc"   : info.CRC,
                })
        return ArchiveInfo(path, "zip", entries)

    def _extract_zip(self, path, out, password, selected) -> ExtractionResult:
        pwd = password if password else None
        extracted = []
        with zipfile.ZipFile(path, 'r') as zf:
            members = zf.infolist()
            for member in members:
                if self._cancel:
                    break
                if selected and member.filename not in selected:
                    continue
                try:
                    zf.extract(member, path=str(out), pwd=pwd)
                    extracted.append(member.filename)
                    if self._progress_cb:
                        self._progress_cb(len(extracted), len(members),
                                          member.filename)
                except Exception as e:
                    logger.warning(f"ZIP 항목 추출 실패 {member.filename}: {e}")
        return ExtractionResult(True, str(out), extracted)

    # ── 7Z ──────────────────────────────────────────────────
    def _list_7z(self, path, password) -> ArchiveInfo:
        if not HAS_7Z:
            return ArchiveInfo(path, "7z",
                               [{"name": "⚠ py7zr 미설치", "size": 0}])
        entries = []
        pw = password.decode('utf-8', errors='replace') if password else None
        with py7zr.SevenZipFile(path, 'r', password=pw) as zf:
            for info in zf.list():
                entries.append({
                    "name"  : info.filename,
                    "size"  : info.uncompressed or 0,
                    "is_dir": info.is_directory,
                })
        return ArchiveInfo(path, "7z", entries)

    def _extract_7z(self, path, out, password, selected) -> ExtractionResult:
        if not HAS_7Z:
            return ExtractionResult(False, str(out), [],
                                    "py7zr 미설치: pip install py7zr")
        pw = password.decode('utf-8', errors='replace') if password else None
        extracted = []
        with py7zr.SevenZipFile(path, 'r', password=pw) as zf:
            if selected:
                zf.extract(path=str(out), targets=selected)
                extracted = selected
            else:
                zf.extractall(path=str(out))
                extracted = [i.filename for i in zf.list()]
        return ExtractionResult(True, str(out), extracted)

    # ── RAR ─────────────────────────────────────────────────
    def _list_rar(self, path, password) -> ArchiveInfo:
        if not HAS_RAR:
            return ArchiveInfo(path, "rar",
                               [{"name": "⚠ rarfile 미설치", "size": 0}])
        entries = []
        with rarfile.RarFile(path) as rf:
            if password:
                rf.setpassword(password)
            for info in rf.infolist():
                entries.append({
                    "name"  : info.filename,
                    "size"  : info.file_size,
                    "is_dir": info.is_dir(),
                })
        return ArchiveInfo(path, "rar", entries)

    def _extract_rar(self, path, out, password, selected) -> ExtractionResult:
        if not HAS_RAR:
            return ExtractionResult(False, str(out), [],
                                    "rarfile 미설치: pip install rarfile")
        extracted = []
        with rarfile.RarFile(path) as rf:
            if password:
                rf.setpassword(password)
            members = rf.infolist()
            for member in members:
                if self._cancel:
                    break
                if selected and member.filename not in selected:
                    continue
                rf.extract(member, path=str(out))
                extracted.append(member.filename)
        return ExtractionResult(True, str(out), extracted)

    # ── TAR 계열 ─────────────────────────────────────────────
    def _list_tar(self, path, fmt) -> ArchiveInfo:
        mode_map = {
            "tar": "r:", "tgz": "r:gz", "tbz2": "r:bz2", "txz": "r:xz"
        }
        mode = mode_map.get(fmt, "r:*")
        entries = []
        with tarfile.open(path, mode) as tf:
            for m in tf.getmembers():
                entries.append({
                    "name"  : m.name,
                    "size"  : m.size,
                    "is_dir": m.isdir(),
                })
        return ArchiveInfo(path, fmt, entries)

    def _extract_tar(self, path, out, fmt, selected) -> ExtractionResult:
        mode_map = {
            "tar": "r:", "tgz": "r:gz", "tbz2": "r:bz2", "txz": "r:xz"
        }
        mode = mode_map.get(fmt, "r:*")
        extracted = []
        with tarfile.open(path, mode) as tf:
            members = tf.getmembers()
            for m in members:
                if self._cancel:
                    break
                if selected and m.name not in selected:
                    continue
                tf.extract(m, path=str(out), set_attrs=False)
                extracted.append(m.name)
        return ExtractionResult(True, str(out), extracted)

    # ── GZ (단일 파일) ───────────────────────────────────────
    def _extract_gz(self, path, out) -> ExtractionResult:
        p        = Path(path)
        out_name = p.stem if p.stem != p.name else p.name + ".out"
        out_file = out / out_name
        with gzip.open(path, 'rb') as f_in:
            with open(out_file, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        return ExtractionResult(True, str(out), [str(out_file)])

    # ── BZ2 (단일 파일) ──────────────────────────────────────
    def _extract_bz2(self, path, out) -> ExtractionResult:
        p        = Path(path)
        out_name = p.stem if p.stem != p.name else p.name + ".out"
        out_file = out / out_name
        with bz2.open(path, 'rb') as f_in:
            with open(out_file, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        return ExtractionResult(True, str(out), [str(out_file)])

    # ── XZ/LZMA ─────────────────────────────────────────────
    def _extract_xz(self, path, out) -> ExtractionResult:
        p        = Path(path)
        out_name = p.stem if p.stem != p.name else p.name + ".out"
        out_file = out / out_name
        with lzma.open(path, 'rb') as f_in:
            with open(out_file, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        return ExtractionResult(True, str(out), [str(out_file)])

    # ── ZSTD ────────────────────────────────────────────────
    def _extract_zstd(self, path, out) -> ExtractionResult:
        if not HAS_ZSTD:
            return ExtractionResult(False, str(out), [],
                                    "zstandard 미설치: pip install zstandard")
        p        = Path(path)
        out_name = p.stem if p.stem != p.name else p.name + ".out"
        out_file = out / out_name
        dctx = zstd.ZstdDecompressor()
        with open(path, 'rb') as f_in:
            with open(out_file, 'wb') as f_out:
                dctx.copy_stream(f_in, f_out)
        return ExtractionResult(True, str(out), [str(out_file)])

    # ── ULTZ ────────────────────────────────────────────────
    def _list_ultz(self, path, password) -> ArchiveInfo:
        from core.compressor import UltraCompressor
        uc      = UltraCompressor()
        entries_raw = uc.list_archive(path, password)
        entries = [{"name": e["name"], "size": e["size"],
                    "is_dir": False} for e in entries_raw]
        return ArchiveInfo(path, "ultz", entries)

    def _extract_ultz(self, path, out, password, selected) -> ExtractionResult:
        from core.compressor import UltraCompressor
        uc     = UltraCompressor()
        result = uc.decompress_file(
            str(path), str(out), password=password,
            selected_files=selected,
        )
        files = [str(f) for f in out.rglob("*") if f.is_file()]
        return ExtractionResult(result.success, str(out), files, result.error)

    # ── ALZ / EGG (내부 구현) ───────────────────────────────
    def _list_alz_egg(self, path, fmt) -> ArchiveInfo:
        """ALZ/EGG 파일 목록 (헤더 파싱)"""
        entries = []
        try:
            entries = self._parse_alz_header(path)
        except Exception as e:
            entries = [{"name": f"⚠ 파싱 오류: {e}", "size": 0}]
        return ArchiveInfo(path, fmt, entries)

    def _parse_alz_header(self, path: str) -> List[Dict]:
        """ALZ 파일 헤더 파싱 (기본 구현)"""
        entries = []
        with open(path, 'rb') as f:
            magic = f.read(4)
            if magic != b'ALZ\x01':
                # EGG 포맷 시도
                f.seek(0)
                entries = self._parse_egg_header(f)
                return entries

            # ALZ 헤더 파싱
            while True:
                sig = f.read(4)
                if len(sig) < 4:
                    break
                if sig == b'ALZ\x02':  # 로컬 파일 헤더
                    fn_len = struct.unpack_from('<H', f.read(2))[0] \
                        if hasattr(self, '_import_struct') else \
                        int.from_bytes(f.read(2), 'little')
                    fn    = f.read(fn_len).decode('cp949', errors='replace')
                    attrs = f.read(13)  # 기타 속성
                    size  = int.from_bytes(attrs[4:8], 'little') \
                        if len(attrs) >= 8 else 0
                    entries.append({"name": fn, "size": size, "is_dir": False})
                else:
                    break
        return entries

    def _parse_egg_header(self, f) -> List[Dict]:
        """EGG 포맷 기본 파싱"""
        entries = []
        data = f.read()
        # EGG MAGIC: 0x41455A4C
        pos = 0
        while pos < len(data) - 4:
            if data[pos:pos+4] == b'AEFL':  # 파일 헤더 마커
                try:
                    fn_len = int.from_bytes(data[pos+8:pos+10], 'little')
                    fn     = data[pos+10:pos+10+fn_len].decode('utf-8', errors='replace')
                    entries.append({"name": fn, "size": 0, "is_dir": False})
                    pos   += 10 + fn_len
                except Exception:
                    pos += 1
            else:
                pos += 1
        return entries

    def _extract_alz_egg(self, path, out, fmt) -> ExtractionResult:
        """ALZ/EGG 압축 해제 (unalz 또는 7z 커맨드라인 시도)"""
        # unalz 라이브러리 시도
        if HAS_UNALZ:
            try:
                import unalz
                unalz.extract(path, str(out))
                files = [str(f) for f in out.rglob("*") if f.is_file()]
                return ExtractionResult(True, str(out), files)
            except Exception as e:
                logger.warning(f"unalz 실패: {e}")

        # 시스템 7z 커맨드라인 시도
        import subprocess
        try:
            result = subprocess.run(
                ["7z", "x", path, f"-o{out}", "-y"],
                capture_output=True, text=True, timeout=300
            )
            if result.returncode == 0:
                files = [str(f) for f in out.rglob("*") if f.is_file()]
                return ExtractionResult(True, str(out), files)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

        return ExtractionResult(
            False, str(out), [],
            f"{fmt.upper()} 압축 해제 실패.\n"
            "7-Zip을 설치하거나 pip install unalz를 실행하세요."
        )

    # ── 단일 파일 목록 ───────────────────────────────────────
    def _list_single(self, path, fmt) -> ArchiveInfo:
        p       = Path(path)
        name    = p.stem if p.stem != p.name else p.name + ".out"
        size    = p.stat().st_size
        return ArchiveInfo(path, fmt, [{"name": name, "size": size, "is_dir": False}])


import struct  # _parse_alz_header에서 사용

def get_supported_formats() -> Dict[str, bool]:
    return {
        "zip" : True,
        "7z"  : HAS_7Z,
        "rar" : HAS_RAR,
        "tar" : True,
        "gz"  : True,
        "bz2" : True,
        "xz"  : True,
        "zstd": HAS_ZSTD,
        "ultz": True,
        "alz" : True,   # 기본 파싱 제공
        "egg" : True,   # 기본 파싱 제공
    }
