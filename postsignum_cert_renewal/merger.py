"""Certificate merging module."""

import glob
import shutil
import getpass
from pathlib import Path
from typing import Optional

from .config import CertificateConfig
from .utils import find_certificate_files, is_certificate, is_private_key
from . import crypto_utils


class CertificateMerger:
    """Handles merging of private key and public certificate."""
    
    def __init__(self, config: CertificateConfig, source_dir: Path, target_dir: Optional[Path] = None):
        """Initialize certificate merger.
        
        Args:
            config: Certificate configuration.
            source_dir: Source directory containing certificate files.
            target_dir: Target directory for merged certificate (defaults to source_dir).
        """
        self.config = config
        self.source_dir = Path(source_dir)
        self.target_dir = Path(target_dir) if target_dir else self.source_dir
        self.target_dir.mkdir(parents=True, exist_ok=True)
    
    def find_and_verify_files(
        self,
        private_key_path: Optional[Path] = None,
        public_cert_path: Optional[Path] = None
    ) -> tuple[Path, Path]:
        """Find and verify certificate files.
        
        Args:
            private_key_path: Optional explicit path to private key.
            public_cert_path: Optional explicit path to public certificate.
            
        Returns:
            Tuple of (private_key_path, public_cert_path).
            
        Raises:
            FileNotFoundError: If required files are not found.
            ValueError: If files are not valid.
        """
        print(">>>> Finding certificate files")
        
        # If explicit paths provided, use them
        if private_key_path and public_cert_path:
            private_key_path = Path(private_key_path)
            public_cert_path = Path(public_cert_path)
        else:
            # Auto-detect files
            _, auto_key, auto_cert = find_certificate_files(self.source_dir)
            
            private_key_path = private_key_path or auto_key
            public_cert_path = public_cert_path or auto_cert
        
        # Verify private key exists
        if not private_key_path or not private_key_path.exists():
            # Try to find it by standard name
            default_key = self.source_dir / self.config.private_key_filename
            if default_key.exists():
                private_key_path = default_key
            else:
                raise FileNotFoundError(
                    f"Private key not found in {self.source_dir}. "
                    f"Expected: {self.config.private_key_filename}"
                )
        
        # Verify public certificate exists
        if not public_cert_path or not public_cert_path.exists():
            # Try to find PostSignum certificate (QCA*.pem pattern)
            qca_certs = list(self.source_dir.glob("QCA*.pem"))
            if qca_certs:
                public_cert_path = qca_certs[0]
            else:
                # Try standard name
                default_cert = self.source_dir / self.config.public_cert_filename
                if default_cert.exists():
                    public_cert_path = default_cert
                else:
                    raise FileNotFoundError(
                        f"Public certificate not found in {self.source_dir}. "
                        f"Expected: {self.config.public_cert_filename} or QCA*.pem"
                    )
        
        print(f"  - Private key: {private_key_path}")
        print(f"  - Public certificate: {public_cert_path}")
        
        # Verify files are valid
        if not is_private_key(private_key_path):
            raise ValueError(f"File is not a valid private key: {private_key_path}")
        
        if not is_certificate(public_cert_path):
            raise ValueError(f"File is not a valid certificate: {public_cert_path}")
        
        return private_key_path, public_cert_path
    
    def copy_and_merge(
        self,
        private_key_path: Path,
        public_cert_path: Path,
        output_name: Optional[str] = None
    ) -> Path:
        """Copy certificate files and merge into PKCS#12 format.
        
        Args:
            private_key_path: Path to private key.
            public_cert_path: Path to public certificate.
            output_name: Optional custom output filename.
            
        Returns:
            Path to the merged PKCS#12 file.
        """
        print(">>>> Copying and merging certificates")
        
        # Ensure paths are Path objects
        private_key_path = Path(private_key_path)
        public_cert_path = Path(public_cert_path)
        
        # Copy public certificate to standard location
        target_cert_path = self.target_dir / self.config.public_cert_filename
        # Resolve to absolute paths for comparison
        if public_cert_path.resolve() != target_cert_path.resolve():
            shutil.copy(public_cert_path, target_cert_path)
            print(f"  - Copied certificate to: {target_cert_path}")
        else:
            print(f"  - Certificate already in place: {target_cert_path}")
        
        # Copy private key to standard location if not already there
        target_key_path = self.target_dir / self.config.private_key_filename
        # Resolve to absolute paths for comparison
        if private_key_path.resolve() != target_key_path.resolve():
            shutil.copy(private_key_path, target_key_path)
            print(f"  - Copied private key to: {target_key_path}")
        else:
            print(f"  - Private key already in place: {target_key_path}")
        
        # Create merged PKCS#12 file
        output_name = output_name or self.config.joined_filename
        p12_path = self.target_dir / output_name
        
        # Prompt for PKCS#12 password
        print("\nEnter password to protect the PKCS#12 file:")
        password = getpass.getpass("Password: ")
        if not password:
            print("Warning: Using empty password for PKCS#12 file")
            password = ""
        
        try:
            # Use crypto_utils to create PKCS#12
            crypto_utils.create_pkcs12(
                private_key_path=target_key_path,
                certificate_path=target_cert_path,
                output_path=p12_path,
                password=password.encode('utf-8')
            )
            print(f"  - Merged certificate (PKCS#12): {p12_path}")
            
            # Verify the PKCS#12 file was created
            if p12_path.exists():
                print(f"  ✓ PKCS#12 file created successfully")
            
            print("\n>>>> Certificate merged successfully!")
            print(f"PKCS#12 file contains: private key + public certificate")
            return p12_path
        except Exception as e:
            print(f"Error creating PKCS#12 file: {e}")
            raise
    
    def merge_certificates(
        self,
        private_key_path: Optional[Path] = None,
        public_cert_path: Optional[Path] = None,
        output_name: Optional[str] = None
    ) -> Path:
        """Find, verify, and merge certificate files.
        
        Args:
            private_key_path: Optional explicit path to private key.
            public_cert_path: Optional explicit path to public certificate.
            output_name: Optional custom output filename.
            
        Returns:
            Path to the merged PKCS#12 file.
        """
        # Find and verify files
        private_key, public_cert = self.find_and_verify_files(
            private_key_path,
            public_cert_path
        )
        
        # Copy and merge
        return self.copy_and_merge(private_key, public_cert, output_name)

