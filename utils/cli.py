"""
UltraCompressor v3.0 - 커맨드라인 인터페이스
usage: python main.py [options]
"""

import os
import sys
import argparse
from pathlib import Path
from typing import List, Optional


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="UltraCompressor",
        description="UltraCompressor v3.0 - 최고성능 압축 프로그램",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예시:
  # 파일 압축 (Zstd 레벨22)
  python main.py --compress file.txt --output file.ultz --algo zstd --level 22

  # 파일 압축 (비밀번호)
  python main.py --compress file.txt --password mypassword

  # 압축 해제
  python main.py --extract archive.ultz --output ./extracted/

  # 파일 목록 보기
  python main.py --list archive.zip

  # 체크섬 계산
  python main.py --checksum file.txt

  # 분할 압축 (100MB 조각)
  python main.py --compress bigfile.iso --split 100

  # 안전 삭제
  python main.py --wipe secret.txt
""")

    # 작업 모드
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--compress",        metavar="PATH",
                      help="파일/폴더 압축")
    mode.add_argument("--extract",         metavar="ARCHIVE",
                      help="압축 해제")
    mode.add_argument("--extract-here",    metavar="ARCHIVE",
                      help="현재 폴더에 압축 해제")
    mode.add_argument("--extract-to",      metavar="ARCHIVE",
                      help="폴더 선택 후 압축 해제 (GUI)")
    mode.add_argument("--list",            metavar="ARCHIVE",
                      help="압축 파일 내용 목록")
    mode.add_argument("--checksum",        metavar="PATH",
                      help="체크섬 계산")
    mode.add_argument("--wipe",            metavar="PATH",
                      help="안전 삭제 (DoD 7패스)")
    mode.add_argument("--analyze",         metavar="PATH",
                      help="파일 분석 및 최적 설정 추천")
    mode.add_argument("--register-menu",   action="store_true",
                      help="Windows 우클릭 메뉴 등록")
    mode.add_argument("--unregister-menu", action="store_true",
                      help="Windows 우클릭 메뉴 제거")

    # 옵션
    parser.add_argument("--output",   "-o", metavar="PATH",
                        help="출력 경로")
    parser.add_argument("--algo",     "-a", default="auto",
                        choices=["auto", "zstd", "lzma", "gzip", "bz2", "store"],
                        help="압축 알고리즘 (기본: auto)")
    parser.add_argument("--level",    "-l", type=int, default=19,
                        help="압축 레벨 (Zstd: 1-22, 기본: 19)")
    parser.add_argument("--password", "-p", metavar="PASSWORD",
                        help="암호화 비밀번호")
    parser.add_argument("--solid",    action="store_true",
                        help="솔리드 압축 모드")
    parser.add_argument("--split",    type=int, default=0, metavar="MB",
                        help="분할 크기 (MB, 0=미분할)")
    parser.add_argument("--threads",  "-t", type=int, default=0,
                        help="스레드 수 (0=자동)")
    parser.add_argument("--select",   nargs="+", metavar="FILE",
                        help="선택적 추출할 파일 목록")
    parser.add_argument("--no-verify", action="store_true",
                        help="체크섬 검증 건너뜀")
    parser.add_argument("--verbose",  "-v", action="store_true",
                        help="상세 출력")
    parser.add_argument("--gui",      "-g", action="store_true",
                        help="GUI 모드 강제 실행")

    return parser


def run_cli(args: argparse.Namespace) -> int:
    """CLI 모드 실행. 반환: 종료 코드 (0=성공)"""

    password = args.password.encode('utf-8') if args.password else None
    verbose  = args.verbose

    def vprint(*a, **kw):
        if verbose:
            print(*a, **kw)

    # ── 압축 ────────────────────────────────────────────────
    if args.compress:
        from core.compressor import UltraCompressor
        from core.analyzer   import get_optimal_settings

        paths = [args.compress]
        if Path(args.compress).is_dir():
            paths = [args.compress]

        # AI 자동 설정
        if args.algo == "auto":
            settings = get_optimal_settings(paths)
            algo  = settings["algorithm"]
            level = settings["level"]
            solid = settings.get("solid", args.solid)
            vprint(f"[AI 분석] 추천: {algo} Lv{level}"
                   f"{'  솔리드' if solid else ''}")
            vprint(f"          이유: {settings.get('note', '')}")
        else:
            algo  = args.algo
            level = args.level
            solid = args.solid

        output = args.output
        if not output:
            output = args.compress + ".ultz"

        def progress(stats):
            if verbose:
                pct  = (stats.processed_bytes / max(stats.total_bytes, 1)) * 100
                print(f"\r  {pct:.1f}% | {stats.speed_mbps:.1f} MB/s"
                      f" | {stats.current_file}", end="", flush=True)

        uc = UltraCompressor(
            algorithm=algo, level=level, solid_mode=solid,
            num_threads=args.threads or None,
            progress_callback=progress,
        )

        if Path(args.compress).is_file():
            result = uc.compress_file(args.compress, output, password=password)
        else:
            result = uc.compress_files(paths, output, password=password)

        if verbose:
            print()

        if result.success:
            print(f"[완료] {result.output_path}")
            print(f"  원본: {result.original_size:,} bytes"
                  f"  →  압축: {result.compressed_size:,} bytes"
                  f"  ({result.ratio_pct:.1f}% 절감)")
            print(f"  속도: {result.speed_mbps:.1f} MB/s"
                  f"  시간: {result.elapsed_time:.2f}s")

            # 분할 압축
            if args.split > 0:
                from core.splitter import SplitArchive
                sp    = SplitArchive(part_size_mb=args.split)
                parts = sp.split(output)
                os.remove(output)
                print(f"  분할: {len(parts)}개 조각")
        else:
            print(f"[오류] {result.error}")
            return 1
        return 0

    # ── 압축 해제 ────────────────────────────────────────────
    elif args.extract or args.extract_here:
        arch    = args.extract or args.extract_here
        out_dir = args.output

        if args.extract_here:
            out_dir = str(Path(arch).parent)
        elif not out_dir:
            out_dir = str(Path(arch).parent / Path(arch).stem)

        from core.extractor import MultiFormatExtractor

        def prog(cur, total, name=""):
            if verbose and total > 0:
                pct = cur / total * 100
                print(f"\r  {pct:.0f}% {name}", end="", flush=True)

        ext    = MultiFormatExtractor(progress_callback=prog)
        result = ext.extract(arch, out_dir, password=password,
                             selected_files=args.select)
        if verbose:
            print()

        if result.success:
            print(f"[완료] {result.file_count}개 파일 → {out_dir}")
        else:
            print(f"[오류] {result.error}")
            return 1
        return 0

    # ── 목록 ────────────────────────────────────────────────
    elif args.list:
        from core.extractor import MultiFormatExtractor
        ext  = MultiFormatExtractor()
        info = ext.list_archive(args.list, password=password)
        print(f"[{info.format.upper()}] {args.list}")
        print(f"파일 수: {info.file_count}  총 크기: {info.total_size:,} bytes")
        print("-" * 60)
        for e in info.entries:
            size_str = f"{e['size']:>12,}" if not e.get('is_dir') else "         <DIR>"
            enc_str  = " [ENC]" if e.get("encrypted") else ""
            print(f"  {size_str}  {e['name']}{enc_str}")
        return 0

    # ── 체크섬 ───────────────────────────────────────────────
    elif args.checksum:
        from core.checksum import ChecksumVerifier
        cv     = ChecksumVerifier()
        result = cv.compute(args.checksum)
        print(f"[체크섬] {Path(args.checksum).name}")
        for alg, val in result.items():
            print(f"  {alg.upper():8s}: {val}")
        return 0

    # ── 안전 삭제 ────────────────────────────────────────────
    elif args.wipe:
        from core.crypto import SecureWiper
        print(f"[경고] DoD 7패스 안전 삭제: {args.wipe}")
        confirm = input("계속하시겠습니까? (yes/no): ")
        if confirm.lower() != 'yes':
            print("취소")
            return 0

        def prog(p, t):
            print(f"\r  패스 {p}/{t}", end="", flush=True)

        wiper = SecureWiper(progress_callback=prog)
        ok    = wiper.wipe_file(args.wipe)
        print()
        print("[완료]" if ok else "[실패]", f"{args.wipe} 삭제")
        return 0 if ok else 1

    # ── 파일 분석 ────────────────────────────────────────────
    elif args.analyze:
        from core.analyzer import analyze_file
        result = analyze_file(args.analyze)
        print(f"[분석] {Path(args.analyze).name}")
        print(f"  타입:       {result.file_type}")
        print(f"  엔트로피:   {result.entropy:.3f} bits/byte")
        print(f"  이미 압축:  {'예' if result.is_already_compressed else '아니오'}")
        print(f"  추천 알고:  {result.recommended_algorithm} Lv{result.recommended_level}")
        print(f"  예상 압축률: {result.estimated_ratio*100:.1f}%")
        print(f"  이유:       {result.reason}")
        return 0

    # ── 메뉴 등록/제거 ───────────────────────────────────────
    elif args.register_menu:
        from utils.registry import create_reg_files, create_reg_bat
        app_dir = str(Path(__file__).resolve().parent.parent)
        create_reg_bat(app_dir)
        print("[안내] register_menu.bat을 관리자 권한으로 실행하세요")
        return 0

    elif args.unregister_menu:
        from utils.registry import create_unreg_bat
        app_dir = str(Path(__file__).resolve().parent.parent)
        create_unreg_bat(app_dir)
        print("[안내] unregister_menu.bat을 관리자 권한으로 실행하세요")
        return 0

    return 0


def parse_and_run() -> Optional[int]:
    """
    CLI 인수가 있으면 CLI 모드 실행,
    없으면 GUI 모드 실행 (None 반환)
    """
    parser = build_parser()

    # sys.argv에 압축 파일이 직접 전달된 경우 처리
    # (Windows 컨텍스트 메뉴에서 파일 경로만 전달될 때)
    cli_flags = {
        "--compress", "--extract", "--extract-here", "--extract-to",
        "--list", "--checksum", "--wipe", "--analyze",
        "--register-menu", "--unregister-menu", "--gui",
    }
    has_cli_flag = any(a in cli_flags or a.startswith("--") for a in sys.argv[1:])

    if not has_cli_flag and len(sys.argv) > 1:
        # 파일 경로만 전달된 경우 → GUI 열기
        return None

    if len(sys.argv) == 1:
        return None   # 인수 없음 → GUI

    args = parser.parse_args()
    if args.gui:
        return None   # GUI 강제

    return run_cli(args)
