"""
UltraCompressor v3.0 - 멀티코어 병렬처리 워커 풀
QThread 기반 비동기 작업 실행
"""

import os
import time
import traceback
from pathlib import Path
from typing import Optional, Callable, Any, List

from PyQt6.QtCore import QThread, pyqtSignal, QObject


class WorkerThread(QThread):
    """
    범용 백그라운드 워커 스레드
    - 압축/해제/분석 등 모든 비동기 작업 처리
    - 진행상황 시그널 전송
    - 취소 지원
    """
    # 시그널 정의
    progress   = pyqtSignal(int, int, str)    # (processed, total, status_msg)
    speed      = pyqtSignal(float)             # MB/s
    finished   = pyqtSignal(bool, str, object) # (success, message, result_obj)
    log        = pyqtSignal(str)               # 로그 메시지

    def __init__(
        self,
        task_fn: Callable,
        *args,
        parent: Optional[QObject] = None,
        **kwargs,
    ):
        super().__init__(parent)
        self._task_fn = task_fn
        self._args    = args
        self._kwargs  = kwargs
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            result = self._task_fn(*self._args, **self._kwargs)
            if not self._cancelled:
                if hasattr(result, 'success'):
                    self.finished.emit(result.success,
                                       result.error or "완료",
                                       result)
                else:
                    self.finished.emit(True, "완료", result)
        except Exception as e:
            tb = traceback.format_exc()
            self.finished.emit(False, str(e), None)
            self.log.emit(f"오류:\n{tb}")


class AnalysisWorker(QThread):
    """파일 분석 전용 워커"""
    analysis_done = pyqtSignal(dict)
    error         = pyqtSignal(str)

    def __init__(self, paths: List[str], parent=None):
        super().__init__(parent)
        self.paths = paths

    def run(self):
        try:
            from core.analyzer import FileAnalyzer
            analyzer = FileAnalyzer()
            result   = analyzer.recommend_for_files(self.paths)
            self.analysis_done.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class CompressionWorker(QThread):
    """압축 전용 워커"""
    progress   = pyqtSignal(int, int, str)
    speed      = pyqtSignal(float)
    finished   = pyqtSignal(bool, str, object)
    log        = pyqtSignal(str)

    def __init__(
        self,
        input_paths: List[str],
        output_path: str,
        algorithm:  str   = "auto",
        level:      int   = 19,
        password:   Optional[bytes] = None,
        solid:      bool  = False,
        split_mb:   int   = 0,
        parent=None,
    ):
        super().__init__(parent)
        self.input_paths = input_paths
        self.output_path = output_path
        self.algorithm   = algorithm
        self.level       = level
        self.password    = password
        self.solid       = solid
        self.split_mb    = split_mb
        self._compressor = None

    def cancel(self):
        if self._compressor:
            self._compressor.cancel()

    def _progress_cb(self, stats):
        self.progress.emit(
            stats.processed_bytes,
            stats.total_bytes,
            stats.current_file,
        )
        self.speed.emit(stats.speed_mbps)

    def run(self):
        try:
            from core.compressor import UltraCompressor

            self._compressor = UltraCompressor(
                algorithm=self.algorithm,
                level=self.level,
                solid_mode=self.solid,
                progress_callback=self._progress_cb,
            )

            if len(self.input_paths) == 1:
                result = self._compressor.compress_file(
                    self.input_paths[0],
                    self.output_path,
                    password=self.password,
                )
            else:
                result = self._compressor.compress_files(
                    self.input_paths,
                    self.output_path,
                    password=self.password,
                )

            if result.success and self.split_mb > 0:
                from core.splitter import SplitArchive
                splitter = SplitArchive(part_size_mb=self.split_mb)
                parts = splitter.split(self.output_path)
                import os
                os.remove(self.output_path)
                result.output_path = str(parts[0]) if parts else self.output_path
                self.log.emit(f"분할 완료: {len(parts)}개 조각")

            self.finished.emit(result.success, result.error or "압축 완료", result)

        except Exception as e:
            self.finished.emit(False, str(e), None)
            self.log.emit(traceback.format_exc())


class DecompressionWorker(QThread):
    """압축 해제 전용 워커"""
    progress  = pyqtSignal(int, int, str)
    speed     = pyqtSignal(float)
    finished  = pyqtSignal(bool, str, object)
    log       = pyqtSignal(str)

    def __init__(
        self,
        archive_path: str,
        output_dir:   str,
        password:     Optional[bytes] = None,
        selected:     Optional[List[str]] = None,
        parent=None,
    ):
        super().__init__(parent)
        self.archive_path = archive_path
        self.output_dir   = output_dir
        self.password     = password
        self.selected     = selected

    def run(self):
        try:
            from core.extractor import MultiFormatExtractor

            def prog(cur, total, name=""):
                self.progress.emit(cur, total, name)

            ext    = MultiFormatExtractor(progress_callback=prog)
            result = ext.extract(
                self.archive_path,
                self.output_dir,
                password=self.password,
                selected_files=self.selected,
            )
            self.finished.emit(result.success,
                                result.error or "압축 해제 완료",
                                result)
        except Exception as e:
            self.finished.emit(False, str(e), None)
            self.log.emit(traceback.format_exc())


class WipeWorker(QThread):
    """안전 삭제 워커"""
    progress = pyqtSignal(int, int)   # (pass_num, total_passes)
    finished = pyqtSignal(bool, str)

    def __init__(self, paths: List[str], parent=None):
        super().__init__(parent)
        self.paths   = paths
        self._wiper  = None

    def cancel(self):
        if self._wiper:
            self._wiper.cancel()

    def run(self):
        try:
            from core.crypto import SecureWiper
            self._wiper = SecureWiper(
                progress_callback=lambda p, t: self.progress.emit(p, t)
            )
            results = self._wiper.wipe_files(self.paths)
            success = all(results.values())
            failed  = [p for p, ok in results.items() if not ok]
            msg     = (f"완료: {len(self.paths)}개 파일 안전 삭제" if success
                       else f"일부 실패: {failed}")
            self.finished.emit(success, msg)
        except Exception as e:
            self.finished.emit(False, str(e))
