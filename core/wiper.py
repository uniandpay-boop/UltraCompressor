"""
UltraCompressor v3.0 - DoD 5220.22-M 안전 삭제
7패스 오버라이트 + 파일명 무작위화
"""
# wiper 기능은 core/crypto.py의 SecureWiper 클래스에 포함됨
# 이 파일은 편의 임포트 래퍼

from core.crypto import SecureWiper

__all__ = ["SecureWiper"]
