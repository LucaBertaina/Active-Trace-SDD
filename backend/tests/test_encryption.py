"""Tests for app.core.security — encryption utility (Fernet-based AES).

No logging calls exist in the encryption module — this is verified in
test_no_logging_in_encryption_module as per spec encryption § "Encrypted
values never logged".
"""

import ast
import inspect

import pytest
from cryptography.fernet import InvalidToken

from app.core.security import encrypt_value, decrypt_value


class TestEncryptionRoundtrip:
    """Suite: encrypt_value / decrypt_value round-trip correctness."""

    def test_encrypt_decrypt_roundtrip(self):
        """WHEN a plain text is encrypted and then decrypted
        THEN the result matches the original plain text."""
        plain_text = "texto"
        cipher_text = encrypt_value(plain_text)
        result = decrypt_value(cipher_text)
        assert result == plain_text

    def test_encrypt_different_each_time(self):
        """WHEN the same plain text is encrypted twice
        THEN the ciphertexts are different (Fernet uses random IV)."""
        plain_text = "mismo texto"
        c1 = encrypt_value(plain_text)
        c2 = encrypt_value(plain_text)
        assert c1 != c2
        # Both still decrypt correctly
        assert decrypt_value(c1) == plain_text
        assert decrypt_value(c2) == plain_text

    def test_encrypt_empty_string(self):
        """WHEN an empty string is encrypted
        THEN the ciphertext is a valid Fernet token that decrypts to empty."""
        cipher_text = encrypt_value("")
        assert decrypt_value(cipher_text) == ""

    def test_encrypt_unicode(self):
        """WHEN a string with Unicode characters (accents, emoji) is encrypted
        THEN the ciphertext decrypts back to the original Unicode string."""
        plain_text = "ñolë émojis 🎉"
        cipher_text = encrypt_value(plain_text)
        assert decrypt_value(cipher_text) == plain_text

    def test_decrypt_wrong_ciphertext(self):
        """WHEN decrypt_value is called with a tampered ciphertext
        THEN InvalidToken is raised."""
        valid_cipher = encrypt_value("secreto")
        # Tamper: flip a character in the base64 token
        tampered = (
            valid_cipher[:10]
            + ("A" if valid_cipher[10] != "A" else "B")
            + valid_cipher[11:]
        )
        with pytest.raises(InvalidToken):
            decrypt_value(tampered)


class TestEmailEncryption:
    """Suite: encrypt_email / decrypt_email wrappers (Group 14)."""

    def test_encrypt_email_roundtrip(self):
        """WHEN an email is encrypted and then decrypted
        THEN the result matches the original email."""
        from app.core.security import encrypt_email, decrypt_email

        email = "user@example.com"
        cipher = encrypt_email(email)
        result = decrypt_email(cipher)
        assert result == email

    def test_encrypt_email_different_ciphertext_each_time(self):
        """WHEN the same email is encrypted twice
        THEN the ciphertexts are different (Fernet is non-deterministic w/ random IV)."""
        from app.core.security import encrypt_email, decrypt_email

        email = "same@example.com"
        c1 = encrypt_email(email)
        c2 = encrypt_email(email)
        assert c1 != c2
        # Both still decrypt correctly
        assert decrypt_email(c1) == email
        assert decrypt_email(c2) == email


class TestEncryptionModuleAudit:
    """Suite: code-review-level assertions on the encryption module."""

    def test_no_logging_in_encryption_module(self):
        """WHEN the encryption module source is inspected
        THEN there are no logging or print calls in its AST."""
        import app.core.security as sec_mod

        source = inspect.getsource(sec_mod)
        tree = ast.parse(source)

        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                # Check for logging calls (logging.info, logging.debug, etc.)
                if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                    if func.value.id == "logging" and func.attr in ("info", "debug", "warning", "error", "critical", "log", "exception"):
                        pytest.fail(f"Found logging.{func.attr}() call in security.py at line {func.lineno}")
                # Check for print()
                if isinstance(func, ast.Name) and func.id == "print":
                    pytest.fail(f"Found print() call in security.py at line {func.lineno}")
