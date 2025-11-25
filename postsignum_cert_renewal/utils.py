"""Utility functions for certificate management."""

import glob
import shutil
from pathlib import Path
from typing import Optional, List, Tuple

from . import crypto_utils


def check_system_dependencies() -> List[str]:
    """Check if required system dependencies are installed.
    
    Note: This function now returns an empty list as we use native Python libraries.
    Kept for backward compatibility.
    
    Returns:
        List of missing dependencies (always empty now).
    """
    # No longer need openssl or msmtp - using Python libraries
    return []


def find_certificate_files(directory: Path) -> Tuple[Optional[Path], Optional[Path], Optional[Path]]:
    """Find certificate-related files in a directory.
    
    Args:
        directory: Directory to search in.
        
    Returns:
        Tuple of (request_file, private_key, public_cert) paths, or None if not found.
    """
    directory = Path(directory)
    
    # Find request file (.req, .csr)
    request_file = None
    for pattern in ["*.req", "*.csr"]:
        matches = list(directory.glob(pattern))
        if matches:
            request_file = matches[0]
            break
    
    # Find private key (.key, *key.pem)
    private_key = None
    for pattern in ["*.key", "*key.pem", "private*.pem"]:
        matches = list(directory.glob(pattern))
        if matches:
            private_key = matches[0]
            break
    
    # Find public certificate (.pem, .crt, but not key files)
    public_cert = None
    for pattern in ["*.pem", "*.crt", "*.cer"]:
        matches = list(directory.glob(pattern))
        for match in matches:
            # Skip if it looks like a private key file
            if "key" not in match.name.lower() and "private" not in match.name.lower():
                public_cert = match
                break
        if public_cert:
            break
    
    return request_file, private_key, public_cert


def is_certificate_request(file_path: Path) -> bool:
    """Check if a file is a certificate request.
    
    Args:
        file_path: Path to the file to check.
        
    Returns:
        True if the file is a certificate request.
    """
    return crypto_utils.is_valid_csr(file_path)


def is_private_key(file_path: Path) -> bool:
    """Check if a file is a private key.
    
    Args:
        file_path: Path to the file to check.
        
    Returns:
        True if the file is a private key.
    """
    return crypto_utils.is_valid_private_key(file_path)


def is_certificate(file_path: Path) -> bool:
    """Check if a file is a certificate.
    
    Args:
        file_path: Path to the file to check.
        
    Returns:
        True if the file is a certificate.
    """
    return crypto_utils.is_valid_certificate(file_path)


def is_pkcs12(file_path: Path) -> bool:
    """Check if a file is a PKCS#12 file.
    
    Args:
        file_path: Path to the file to check.
        
    Returns:
        True if the file is a PKCS#12 file.
    """
    # Simple check: PKCS#12 files are binary and start with specific bytes
    try:
        with open(file_path, 'rb') as f:
            header = f.read(2)
            # PKCS#12 files typically start with 0x30 0x82 (DER sequence)
            return len(header) == 2 and header[0] == 0x30
    except Exception:
        return False

