"""Cryptography utilities using native Python libraries."""

from pathlib import Path
from typing import Tuple, Optional
import subprocess

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.backends import default_backend
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives.serialization import pkcs12


def generate_rsa_key_and_csr(
    key_size: int,
    country: str,
    organization: str,
    organizational_unit: str,
    common_name: str,
    surname: str,
    given_name: str,
    serial_number: str,
    email_address: str
) -> Tuple[bytes, bytes]:
    """Generate RSA private key and certificate signing request.
    
    Args:
        key_size: RSA key size in bits (2048 or 4096).
        country: Country code (e.g., "CZ").
        organization: Organization name.
        organizational_unit: Organizational unit.
        common_name: Common name.
        surname: Surname.
        given_name: Given name.
        serial_number: Serial number.
        email_address: Email address.
        
    Returns:
        Tuple of (private_key_pem, csr_pem).
    """
    # Generate private key
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=key_size,
        backend=default_backend()
    )
    
    # Build subject
    subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, country),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, organization),
        x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, organizational_unit),
        x509.NameAttribute(NameOID.COMMON_NAME, common_name),
        x509.NameAttribute(NameOID.SURNAME, surname),
        x509.NameAttribute(NameOID.GIVEN_NAME, given_name),
        x509.NameAttribute(NameOID.SERIAL_NUMBER, serial_number),
        x509.NameAttribute(NameOID.EMAIL_ADDRESS, email_address),
    ])
    
    # Generate CSR
    csr = x509.CertificateSigningRequestBuilder().subject_name(
        subject
    ).sign(private_key, hashes.SHA256(), backend=default_backend())
    
    # Serialize to PEM
    private_key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption()
    )
    
    csr_pem = csr.public_bytes(serialization.Encoding.PEM)
    
    return private_key_pem, csr_pem


def load_private_key(key_path: Path, password: Optional[bytes] = None) -> rsa.RSAPrivateKey:
    """Load RSA private key from file.
    
    Args:
        key_path: Path to private key file.
        password: Optional password for encrypted key.
        
    Returns:
        RSA private key object.
    """
    with open(key_path, 'rb') as f:
        key_data = f.read()
    
    private_key = serialization.load_pem_private_key(
        key_data,
        password=password,
        backend=default_backend()
    )
    
    return private_key


def load_certificate(cert_path: Path) -> x509.Certificate:
    """Load X.509 certificate from file.
    
    Args:
        cert_path: Path to certificate file.
        
    Returns:
        Certificate object.
    """
    with open(cert_path, 'rb') as f:
        cert_data = f.read()
    
    cert = x509.load_pem_x509_certificate(cert_data, backend=default_backend())
    
    return cert


def create_pkcs12(
    private_key_path: Path,
    certificate_path: Path,
    output_path: Path,
    password: bytes
) -> None:
    """Create PKCS#12 file from private key and certificate.
    
    Args:
        private_key_path: Path to private key file.
        certificate_path: Path to certificate file.
        output_path: Path for output PKCS#12 file.
        password: Password to protect PKCS#12 file.
    """
    # Load private key and certificate
    private_key = load_private_key(private_key_path)
    certificate = load_certificate(certificate_path)
    
    # Create PKCS#12
    p12 = pkcs12.serialize_key_and_certificates(
        name=None,
        key=private_key,
        cert=certificate,
        cas=None,
        encryption_algorithm=serialization.BestAvailableEncryption(password)
    )
    
    # Write to file
    with open(output_path, 'wb') as f:
        f.write(p12)


def is_valid_private_key(key_path: Path) -> bool:
    """Check if file is a valid private key.
    
    Args:
        key_path: Path to key file.
        
    Returns:
        True if valid private key.
    """
    try:
        load_private_key(key_path)
        return True
    except Exception:
        return False


def is_valid_certificate(cert_path: Path) -> bool:
    """Check if file is a valid certificate.
    
    Args:
        cert_path: Path to certificate file.
        
    Returns:
        True if valid certificate.
    """
    try:
        load_certificate(cert_path)
        return True
    except Exception:
        return False


def is_valid_csr(csr_path: Path) -> bool:
    """Check if file is a valid certificate signing request.
    
    Args:
        csr_path: Path to CSR file.
        
    Returns:
        True if valid CSR.
    """
    try:
        with open(csr_path, 'rb') as f:
            csr_data = f.read()
        x509.load_pem_x509_csr(csr_data, backend=default_backend())
        return True
    except Exception:
        return False


def sign_message_smime(
    message_path: Path,
    output_path: Path,
    signer_cert_path: Path,
    signer_key_path: Path,
    subject: str,
    from_email: str,
    to_email: str
) -> None:
    """Sign a message with S/MIME using openssl command.
    
    Note: S/MIME signing with pure Python cryptography is complex.
    This function uses openssl command if available, otherwise skips signing.
    
    Args:
        message_path: Path to message file to sign.
        output_path: Path for signed output.
        signer_cert_path: Path to signer certificate.
        signer_key_path: Path to signer private key.
        subject: Email subject.
        from_email: From email address.
        to_email: To email address.
    """
    try:
        # Try to use openssl for S/MIME signing (if available)
        result = subprocess.run(
            [
                "openssl", "smime", "-sign",
                "-in", str(message_path),
                "-subject", subject,
                "-from", from_email,
                "-to", to_email,
                "-signer", str(signer_cert_path),
                "-inkey", str(signer_key_path)
            ],
            capture_output=True,
            check=True,
            timeout=30
        )
        
        with open(output_path, 'wb') as f:
            f.write(result.stdout)
    
    except (FileNotFoundError, subprocess.SubprocessError):
        # openssl not available, copy message without S/MIME signing
        print("  Warning: openssl not available for S/MIME signing, sending unsigned message")
        import shutil
        shutil.copy(message_path, output_path)

