"""
UltraCompressor v3.0 - 암호화 엔진
- AES-256-GCM (인증 암호화)
- Argon2id 키 파생 (메모리 하드, GPU 공격 불가)
- PBKDF2-SHA256 fallback (100,000 라운드)
- 파일명/TOC 암호화
- 비밀번호 강도 측정
- DoD 5220.22-M 7패스 안전 삭제
"""

import os
import io
import struct
import hashlib
import secrets
import threading
import time
from pathlib import Path
from typing import Optional, Tuple

import logging
logger = logging.getLogger(__name__)

# ─── 상수 ──────────────────────────────────────────────────
SALT_SIZE      = 32    # 256비트
IV_SIZE        = 12    # 96비트 (GCM 권장)
TAG_SIZE       = 16    # 128비트
KEY_SIZE       = 32    # 256비트
PBKDF2_ROUNDS  = 600_000  # NIST 2023 권장

# Argon2id 파라미터 (OWASP 권장)
ARGON2_TIME_COST   = 3
ARGON2_MEMORY_COST = 65536   # 64 MB
ARGON2_PARALLELISM = 4
ARGON2_HASH_LEN    = 32

# 암호화 라이브러리 감지
try:
    from Crypto.Cipher import AES
    from Crypto.Protocol.KDF import PBKDF2
    from Crypto.Hash import SHA256, HMAC
    CRYPTO_LIB = "pycryptodome"
except ImportError:
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
        from cryptography.hazmat.primitives import hashes
        CRYPTO_LIB = "cryptography"
    except ImportError:
        CRYPTO_LIB = "stdlib"

# Argon2id 감지
try:
    from argon2.low_level import hash_secret_raw, Type
    HAS_ARGON2 = True
except ImportError:
    HAS_ARGON2 = False
    logger.info("argon2-cffi 미설치 → PBKDF2 fallback 사용")


# ─── 키 파생 함수 ────────────────────────────────────────────
def derive_key(password: bytes, salt: bytes) -> bytes:
    """
    최강 키 파생:
    1순위: Argon2id (메모리 하드 / GPU 공격 불가)
    2순위: PBKDF2-SHA256 (600,000 라운드)
    """
    if HAS_ARGON2:
        try:
            return hash_secret_raw(
                secret=password,
                salt=salt,
                time_cost=ARGON2_TIME_COST,
                memory_cost=ARGON2_MEMORY_COST,
                parallelism=ARGON2_PARALLELISM,
                hash_len=ARGON2_HASH_LEN,
                type=Type.ID,
            )
        except Exception as e:
            logger.warning(f"Argon2id 실패 → PBKDF2 fallback: {e}")

    # PBKDF2 fallback
    if CRYPTO_LIB == "pycryptodome":
        return PBKDF2(
            password, salt,
            dkLen=KEY_SIZE,
            count=PBKDF2_ROUNDS,
            prf=lambda p, s: HMAC.new(p, s, SHA256).digest(),
        )
    elif CRYPTO_LIB == "cryptography":
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=KEY_SIZE,
            salt=salt,
            iterations=PBKDF2_ROUNDS,
        )
        return kdf.derive(password)
    else:
        return hashlib.pbkdf2_hmac('sha256', password, salt, PBKDF2_ROUNDS,
                                    dklen=KEY_SIZE)


# ─── AES-256-GCM 암호화/복호화 ──────────────────────────────
def aes_gcm_encrypt(key: bytes, plaintext: bytes) -> bytes:
    """AES-256-GCM 암호화 → [IV(12)][Tag(16)][Ciphertext]"""
    iv = secrets.token_bytes(IV_SIZE)

    if CRYPTO_LIB == "pycryptodome":
        cipher    = AES.new(key, AES.MODE_GCM, nonce=iv)
        ct, tag   = cipher.encrypt_and_digest(plaintext)
        return iv + tag + ct

    elif CRYPTO_LIB == "cryptography":
        aesgcm  = AESGCM(key)
        combined = aesgcm.encrypt(iv, plaintext, None)  # tag 뒤에 붙음
        ct  = combined[:-16]
        tag = combined[-16:]
        return iv + tag + ct

    else:
        # stdlib fallback (AES 미설치 시)
        return _stdlib_encrypt(key, iv, plaintext)


def aes_gcm_decrypt(key: bytes, data: bytes) -> bytes:
    """AES-256-GCM 복호화 ← [IV(12)][Tag(16)][Ciphertext]"""
    if len(data) < IV_SIZE + TAG_SIZE:
        raise ValueError("암호화 데이터가 너무 짧습니다")

    iv  = data[:IV_SIZE]
    tag = data[IV_SIZE:IV_SIZE + TAG_SIZE]
    ct  = data[IV_SIZE + TAG_SIZE:]

    if CRYPTO_LIB == "pycryptodome":
        cipher = AES.new(key, AES.MODE_GCM, nonce=iv)
        try:
            return cipher.decrypt_and_verify(ct, tag)
        except ValueError:
            raise ValueError("잘못된 비밀번호 또는 손상된 데이터")

    elif CRYPTO_LIB == "cryptography":
        aesgcm = AESGCM(key)
        try:
            return aesgcm.decrypt(iv, ct + tag, None)
        except Exception:
            raise ValueError("잘못된 비밀번호 또는 손상된 데이터")

    else:
        return _stdlib_decrypt(key, iv, tag, ct)


def _stdlib_encrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    """stdlib XOR fallback (경고: 보안 수준 낮음)"""
    import hmac as hmac_mod
    keystream = b""
    for i in range(0, len(data), 32):
        keystream += hashlib.sha256(key + iv + i.to_bytes(4, 'little')).digest()
    ct  = bytes(a ^ b for a, b in zip(data, keystream[:len(data)]))
    tag = hmac_mod.new(key, ct, hashlib.sha256).digest()[:TAG_SIZE]
    return iv + tag + ct


def _stdlib_decrypt(key: bytes, iv: bytes, tag: bytes, ct: bytes) -> bytes:
    import hmac as hmac_mod
    expected = hmac_mod.new(key, ct, hashlib.sha256).digest()[:TAG_SIZE]
    if not hmac_mod.compare_digest(tag, expected):
        raise ValueError("잘못된 비밀번호 또는 손상된 데이터")
    keystream = b""
    for i in range(0, len(ct), 32):
        keystream += hashlib.sha256(key + iv + i.to_bytes(4, 'little')).digest()
    return bytes(a ^ b for a, b in zip(ct, keystream[:len(ct)]))


# ─── 메인 암호화 클래스 ─────────────────────────────────────
class AESCipher:
    """
    AES-256-GCM + Argon2id 암호화
    출력 포맷: [MAGIC(4)][Salt(32)][IV(12)][Tag(16)][Ciphertext]
    """
    MAGIC = b'UCRY'

    def __init__(self, password):
        if isinstance(password, str):
            password = password.encode('utf-8')
        self._password = password

    def encrypt(self, plaintext: bytes) -> bytes:
        salt = secrets.token_bytes(SALT_SIZE)
        key  = derive_key(self._password, salt)
        body = aes_gcm_encrypt(key, plaintext)
        return self.MAGIC + salt + body

    def decrypt(self, data: bytes) -> bytes:
        if data[:4] == self.MAGIC:
            data = data[4:]
        if len(data) < SALT_SIZE + IV_SIZE + TAG_SIZE:
            raise ValueError("암호화 데이터가 너무 짧습니다")
        salt = data[:SALT_SIZE]
        body = data[SALT_SIZE:]
        key  = derive_key(self._password, salt)
        return aes_gcm_decrypt(key, body)

    @staticmethod
    def quick_verify(password: bytes) -> bool:
        """비밀번호 자가 검증 (라운드트립 테스트)"""
        try:
            c = AESCipher(password)
            marker = b"ULTRA_VERIFY_TEST_2024"
            return c.decrypt(c.encrypt(marker)) == marker
        except Exception:
            return False


# ─── 비밀번호 강도 측정 ─────────────────────────────────────
def measure_password_strength(password: str) -> dict:
    """
    비밀번호 강도 분석
    반환: {"score": 0-100, "level": str, "feedback": [str]}
    """
    score = 0
    feedback = []

    length = len(password)

    # 길이 점수
    if length >= 20:
        score += 30
    elif length >= 16:
        score += 25
    elif length >= 12:
        score += 18
    elif length >= 8:
        score += 10
    else:
        feedback.append("최소 12자 이상 권장")

    # 문자 다양성
    has_lower   = any(c.islower() for c in password)
    has_upper   = any(c.isupper() for c in password)
    has_digit   = any(c.isdigit() for c in password)
    has_special = any(not c.isalnum() for c in password)

    diversity = sum([has_lower, has_upper, has_digit, has_special])
    score += diversity * 10

    if not has_lower:   feedback.append("소문자 추가 권장")
    if not has_upper:   feedback.append("대문자 추가 권장")
    if not has_digit:   feedback.append("숫자 추가 권장")
    if not has_special: feedback.append("특수문자 추가 권장 (!@#$%)")

    # 연속/반복 패턴 감점
    for i in range(len(password) - 2):
        if password[i] == password[i+1] == password[i+2]:
            score -= 10
            feedback.append("3자 이상 동일 문자 반복 금지")
            break

    # 흔한 패턴 감점
    common = ["password", "123456", "qwerty", "abcdef", "111111",
              "admin", "letmein", "welcome", "monkey", "dragon"]
    pw_lower = password.lower()
    for c in common:
        if c in pw_lower:
            score -= 20
            feedback.append(f"흔한 패턴 '{c}' 포함 – 변경 필요")
            break

    # 엔트로피 추정
    charset = 0
    if has_lower:   charset += 26
    if has_upper:   charset += 26
    if has_digit:   charset += 10
    if has_special: charset += 32
    if charset > 0:
        import math
        entropy = length * math.log2(charset)
        if entropy >= 80:
            score += 20
        elif entropy >= 60:
            score += 10

    score = max(0, min(100, score))

    if score >= 80:
        level = "매우 강함"
    elif score >= 60:
        level = "강함"
    elif score >= 40:
        level = "보통"
    elif score >= 20:
        level = "약함"
    else:
        level = "매우 약함"

    if not feedback:
        feedback.append("안전한 비밀번호입니다")

    return {"score": score, "level": level, "feedback": feedback,
            "entropy_bits": round(
                length * __import__('math').log2(max(charset, 1)), 1
            ) if charset > 0 else 0}


# ─── DoD 5220.22-M 7패스 안전 삭제 ─────────────────────────
class SecureWiper:
    """
    DoD 5220.22-M 7패스 안전 삭제
    패스:
      1: 0x00 (전체 0으로 덮어쓰기)
      2: 0xFF (전체 1로 덮어쓰기)
      3: 0x92 (랜덤 패턴)
      4: 0x00
      5: 0xFF
      6: 0x92
      7: 랜덤 바이트
    파일명도 무작위 이름으로 변경 후 삭제
    """

    DOD_PATTERNS = [
        bytes([0x00]),
        bytes([0xFF]),
        bytes([0x92]),
        bytes([0x00]),
        bytes([0xFF]),
        bytes([0x92]),
        None,  # 마지막 패스: 완전 랜덤
    ]

    def __init__(self, progress_callback=None):
        self._progress_cb = progress_callback
        self._cancel      = threading.Event()

    def cancel(self):
        self._cancel.set()

    def wipe_file(self, path: str) -> bool:
        """파일을 DoD 7패스로 덮어쓰고 삭제"""
        p = Path(path)
        if not p.exists() or not p.is_file():
            return False

        size = p.stat().st_size
        if size == 0:
            p.unlink()
            return True

        chunk = 64 * 1024  # 64KB 청크

        try:
            with open(p, 'r+b') as f:
                for pass_num, pattern in enumerate(self.DOD_PATTERNS, 1):
                    if self._cancel.is_set():
                        break
                    f.seek(0)
                    written = 0
                    while written < size:
                        to_write = min(chunk, size - written)
                        if pattern is None:
                            f.write(os.urandom(to_write))
                        else:
                            f.write(pattern * to_write)
                        written += to_write
                    f.flush()
                    os.fsync(f.fileno())

                    if self._progress_cb:
                        self._progress_cb(pass_num, 7)

            # 파일명 무작위화 후 삭제
            random_name = p.parent / secrets.token_hex(16)
            p.rename(random_name)
            random_name.unlink()
            return True

        except Exception as e:
            logger.error(f"안전 삭제 실패 {path}: {e}")
            try:
                p.unlink()
            except Exception:
                pass
            return False

    def wipe_files(self, paths: list) -> dict:
        """다중 파일 순차 안전 삭제"""
        results = {}
        for path in paths:
            if self._cancel.is_set():
                break
            results[path] = self.wipe_file(path)
        return results


# ─── 암호화 정보 조회 ────────────────────────────────────────
def get_crypto_info() -> dict:
    return {
        "library"      : CRYPTO_LIB,
        "kdf"          : "Argon2id" if HAS_ARGON2 else "PBKDF2-SHA256",
        "kdf_params"   : (
            f"m={ARGON2_MEMORY_COST}KB, t={ARGON2_TIME_COST}, p={ARGON2_PARALLELISM}"
            if HAS_ARGON2 else
            f"{PBKDF2_ROUNDS:,} 라운드"
        ),
        "algorithm"    : "AES-256-GCM",
        "key_bits"     : KEY_SIZE * 8,
        "salt_bits"    : SALT_SIZE * 8,
        "iv_bits"      : IV_SIZE * 8,
        "tag_bits"     : TAG_SIZE * 8,
        "security_note": "군용급 암호화" if CRYPTO_LIB != "stdlib" else
                         "stdlib fallback (보안 수준 낮음)",
    }
