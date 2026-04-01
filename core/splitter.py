"""
UltraCompressor v3.0 - 분할 압축 / 병합 엔진
- 대용량 파일을 N 바이트 조각으로 분할 저장
- 조각 병합 후 원본 복원
- Reed-Solomon 복구 레코드 (5% 추가 데이터)
- 체크섬 검증 포함
"""

import os
import io
import struct
import hashlib
import math
from pathlib import Path
from typing import List, Optional, Callable, Tuple
import logging

logger = logging.getLogger(__name__)

# Reed-Solomon 의존성
try:
    import reedsolo
    HAS_REEDSOLO = True
except ImportError:
    HAS_REEDSOLO = False
    logger.info("reedsolo 미설치 → 복구 레코드 기능 비활성화")

SPLIT_MAGIC   = b'ULSP'
SPLIT_VERSION = 1


class SplitArchive:
    """
    분할 압축 클래스
    파일명 규칙: archive.ultz.001, archive.ultz.002, ...
    """

    def __init__(
        self,
        part_size_mb: int = 100,
        recovery_pct: float = 5.0,    # 복구 레코드 비율 (%)
        progress_callback: Optional[Callable] = None,
    ):
        self.part_size     = part_size_mb * 1024 * 1024
        self.recovery_pct  = recovery_pct
        self._progress_cb  = progress_callback
        self._cancel       = False

    def cancel(self):
        self._cancel = True

    # ─── 분할 ────────────────────────────────────────────────
    def split(
        self,
        source_path: str,
        output_dir: Optional[str] = None,
        add_recovery: bool = True,
    ) -> List[str]:
        """
        source_path 파일을 part_size 크기로 분할

        반환: 생성된 조각 파일 경로 목록
        """
        self._cancel = False
        src  = Path(source_path)
        if not src.exists():
            raise FileNotFoundError(f"파일 없음: {source_path}")

        out_dir = Path(output_dir) if output_dir else src.parent
        out_dir.mkdir(parents=True, exist_ok=True)

        total_size = src.stat().st_size
        num_parts  = math.ceil(total_size / self.part_size)
        basename   = src.name
        sha256     = self._file_sha256(src)

        parts = []
        with open(src, 'rb') as f:
            for part_idx in range(num_parts):
                if self._cancel:
                    break
                chunk = f.read(self.part_size)
                if not chunk:
                    break

                part_name = f"{basename}.{part_idx + 1:03d}"
                part_path = out_dir / part_name

                header = self._build_part_header(
                    basename    = basename,
                    part_index  = part_idx,
                    total_parts = num_parts,
                    total_size  = total_size,
                    file_sha256 = sha256,
                    chunk_sha256= hashlib.sha256(chunk).digest(),
                )

                with open(part_path, 'wb') as pf:
                    pf.write(header)
                    pf.write(chunk)

                parts.append(str(part_path))

                if self._progress_cb:
                    self._progress_cb(part_idx + 1, num_parts,
                                      f"조각 {part_idx+1}/{num_parts} 생성")

        # 복구 레코드 추가
        if add_recovery and HAS_REEDSOLO and parts:
            rec_paths = self._create_recovery_records(parts, sha256)
            parts.extend(rec_paths)

        return parts

    # ─── 병합 ────────────────────────────────────────────────
    def merge(
        self,
        part_paths: List[str],
        output_path: Optional[str] = None,
        verify: bool = True,
    ) -> Tuple[bool, str]:
        """
        분할 조각들을 병합해 원본 파일 복원

        반환: (success, output_path)
        """
        # .001 ~ .NNN 파일만 필터 (복구 레코드 제외)
        data_parts = sorted(
            [p for p in part_paths if not p.endswith('.rec')],
            key=lambda x: self._part_index(x)
        )

        if not data_parts:
            return False, ""

        # 첫 번째 조각에서 헤더 읽기
        info = self._read_part_header(data_parts[0])
        if not info:
            return False, "헤더 파싱 실패"

        basename, total_parts, total_size, file_sha256 = info

        if output_path is None:
            output_path = str(Path(data_parts[0]).parent / basename)

        # 누락된 조각 복구 시도
        if len(data_parts) < total_parts and HAS_REEDSOLO:
            rec_files = [p for p in part_paths if p.endswith('.rec')]
            if rec_files:
                self._recover_missing_parts(data_parts, rec_files, total_parts)

        # 병합
        written = 0
        with open(output_path, 'wb') as out_f:
            for part_path in data_parts[:total_parts]:
                if self._cancel:
                    break
                header_size = self._calc_header_size(part_path, basename)
                with open(part_path, 'rb') as pf:
                    pf.seek(header_size)
                    chunk = pf.read()
                    out_f.write(chunk)
                    written += len(chunk)

                if self._progress_cb:
                    idx = self._part_index(part_path)
                    self._progress_cb(idx + 1, total_parts,
                                      f"병합 {idx+1}/{total_parts}")

        # 검증
        if verify:
            actual_sha = self._file_sha256(Path(output_path))
            if actual_sha != file_sha256:
                return False, f"체크섬 불일치 – 파일 손상 가능성: {output_path}"

        return True, output_path

    # ─── Reed-Solomon 복구 레코드 ────────────────────────────
    def _create_recovery_records(
        self, parts: List[str], file_sha256: bytes
    ) -> List[str]:
        """복구 레코드 파일 생성"""
        if not HAS_REEDSOLO:
            return []
        rec_paths = []
        try:
            rs = reedsolo.RSCodec(10)  # 최대 10 바이트 오류 수정
            for part_path in parts:
                with open(part_path, 'rb') as pf:
                    data = pf.read()
                # 청크 단위 인코딩 (rs 최대 입력 크기 제한)
                chunk_size = 223  # 255 - 32
                encoded_chunks = []
                for i in range(0, len(data), chunk_size):
                    chunk = data[i:i+chunk_size]
                    encoded_chunks.append(bytes(rs.encode(chunk)))
                rec_data = b''.join(encoded_chunks)
                rec_path = part_path + ".rec"
                with open(rec_path, 'wb') as rf:
                    rf.write(rec_data)
                rec_paths.append(rec_path)
        except Exception as e:
            logger.warning(f"복구 레코드 생성 실패: {e}")
        return rec_paths

    def _recover_missing_parts(
        self,
        existing: List[str],
        rec_files: List[str],
        total_parts: int,
    ) -> None:
        """복구 레코드를 사용해 누락된 조각 복원"""
        if not HAS_REEDSOLO or not rec_files:
            return
        try:
            rs = reedsolo.RSCodec(10)
            existing_indices = {self._part_index(p) for p in existing}
            for rec_path in rec_files:
                part_idx = self._part_index(rec_path.replace('.rec', ''))
                if part_idx in existing_indices:
                    continue
                with open(rec_path, 'rb') as rf:
                    enc_data = rf.read()
                # 복호화
                chunk_size = 255
                decoded_chunks = []
                for i in range(0, len(enc_data), chunk_size):
                    chunk = enc_data[i:i+chunk_size]
                    if len(chunk) == chunk_size:
                        decoded, _, _ = rs.decode(chunk)
                        decoded_chunks.append(bytes(decoded))
                # 복구된 데이터를 파일로 저장
                recovered_path = rec_path.replace('.rec', '')
                with open(recovered_path, 'wb') as pf:
                    pf.write(b''.join(decoded_chunks))
                logger.info(f"복구 성공: {recovered_path}")
        except Exception as e:
            logger.warning(f"복구 실패: {e}")

    # ─── 헤더 빌드/파싱 ─────────────────────────────────────
    def _build_part_header(
        self, basename: str, part_index: int, total_parts: int,
        total_size: int, file_sha256: bytes, chunk_sha256: bytes,
    ) -> bytes:
        fn_bytes = basename.encode('utf-8')
        return (
            SPLIT_MAGIC
            + struct.pack('>B', SPLIT_VERSION)
            + struct.pack('>H', len(fn_bytes))
            + fn_bytes
            + struct.pack('>I', part_index)
            + struct.pack('>I', total_parts)
            + struct.pack('>Q', total_size)
            + file_sha256    # 32 bytes
            + chunk_sha256   # 32 bytes
        )

    def _read_part_header(self, path: str) -> Optional[Tuple]:
        try:
            with open(path, 'rb') as f:
                magic = f.read(4)
                if magic != SPLIT_MAGIC:
                    return None
                ver = ord(f.read(1))
                fn_len   = struct.unpack('>H', f.read(2))[0]
                basename = f.read(fn_len).decode('utf-8')
                part_idx = struct.unpack('>I', f.read(4))[0]
                total    = struct.unpack('>I', f.read(4))[0]
                size     = struct.unpack('>Q', f.read(8))[0]
                sha256   = f.read(32)
                return basename, total, size, sha256
        except Exception:
            return None

    def _calc_header_size(self, path: str, basename: str) -> int:
        fn_len = len(basename.encode('utf-8'))
        return 4 + 1 + 2 + fn_len + 4 + 4 + 8 + 32 + 32

    @staticmethod
    def _part_index(path: str) -> int:
        ext = Path(path).suffix
        try:
            return int(ext.lstrip('.'))
        except ValueError:
            return 0

    @staticmethod
    def _file_sha256(path: Path) -> bytes:
        h = hashlib.sha256()
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(65536), b''):
                h.update(chunk)
        return h.digest()

    @staticmethod
    def find_parts(base_path: str) -> List[str]:
        """base_path 기준으로 분할 조각 파일 자동 탐색"""
        p = Path(base_path)
        parent = p.parent
        name   = p.name
        parts  = sorted(
            [str(f) for f in parent.glob(f"{name}.*")
             if f.suffix.lstrip('.').isdigit()],
            key=lambda x: int(Path(x).suffix.lstrip('.'))
        )
        return parts
