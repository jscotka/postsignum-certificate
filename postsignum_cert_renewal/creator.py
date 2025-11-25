"""Certificate creation module."""

import os
from email.header import Header
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Optional

from .config import CertificateConfig
from . import crypto_utils
from . import smtp_utils


class CertificateCreator:
    """Handles certificate request creation and submission."""
    
    def __init__(self, config: CertificateConfig, target_dir: Path):
        """Initialize certificate creator.
        
        Args:
            config: Certificate configuration.
            target_dir: Target directory for new certificate files.
        """
        self.config = config
        self.target_dir = Path(target_dir)
        self.target_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_key_and_request(self) -> Path:
        """Generate new private key and certificate request.
        
        Returns:
            Path to the generated certificate request.
        """
        print(">>>> Generating new key and certificate request (using Python cryptography)")
        
        request_path = self.target_dir / self.config.request_filename
        private_key_path = self.target_dir / self.config.private_key_filename
        
        # Parse identity information
        first_name = self.config.name.split(' ')[0]
        last_name = self.config.name.split(' ')[1] if len(self.config.name.split(' ')) > 1 else self.config.name
        
        # Generate key and CSR using cryptography library
        private_key_pem, csr_pem = crypto_utils.generate_rsa_key_and_csr(
            key_size=self.config.key_size,
            country="CZ",
            organization=f"{self.config.full_name} [IČ {self.config.ic}]",
            organizational_unit="1",
            common_name=self.config.full_name,
            surname=last_name,
            given_name=first_name,
            serial_number=self.config.serial_number,
            email_address=self.config.email
        )
        
        # Write private key
        with open(private_key_path, 'wb') as f:
            f.write(private_key_pem)
        
        # Write CSR
        with open(request_path, 'wb') as f:
            f.write(csr_pem)
        
        print(f"  - Private key: {private_key_path}")
        print(f"  - Request: {request_path}")
        
        return request_path
    
    def create_mime_message(self, request_path: Path) -> Path:
        """Create MIME message with certificate request.
        
        Args:
            request_path: Path to certificate request file.
            
        Returns:
            Path to the created MIME message file.
        """
        print(">>>> Creating MIME message")
        
        msg_root = MIMEMultipart('mixed')
        
        msg_text = MIMEText(self.config.plain_message, 'plain', 'utf-8')
        msg_text.replace_header('content-transfer-encoding', 'quoted-printable')
        msg_text.set_payload(self.config.plain_message)
        msg_root.attach(msg_text)
        
        fname = os.path.basename(request_path)
        with open(request_path, 'rb') as f:
            msg_attach = MIMEBase('application', 'octet-stream')
            msg_attach.set_payload(f.read())
            msg_attach.add_header(
                'Content-Disposition', 'attachment',
                filename=(Header(fname, 'utf-8').encode())
            )
            msg_attach.add_header('Content-ID', '<%s>' % (Header(fname)))
            msg_root.attach(msg_attach)
        
        mime_message_path = self.target_dir / self.config.mime_message_filename
        with open(mime_message_path, "w") as fd:
            fd.write(msg_root.as_string())
        
        print(f"  - MIME message: {mime_message_path}")
        return mime_message_path
    
    def sign_and_create_smime(
        self,
        mime_message_path: Path,
        signer_cert_path: Path,
        signer_key_path: Path
    ) -> Path:
        """Sign MIME message with existing certificate.
        
        Args:
            mime_message_path: Path to MIME message.
            signer_cert_path: Path to existing certificate for signing.
            signer_key_path: Path to existing private key for signing.
            
        Returns:
            Path to the signed S/MIME message.
        """
        print(">>>> Signing message with existing certificate")
        
        subject = (
            f"Zadam o vydani nasledneho certifikatu pro tento certifikat: "
            f"{self.config.serial_number}"
        )
        
        smime_message_path = self.target_dir / self.config.smime_message_filename
        
        # Use crypto_utils to sign the message
        crypto_utils.sign_message_smime(
            message_path=mime_message_path,
            output_path=smime_message_path,
            signer_cert_path=signer_cert_path,
            signer_key_path=signer_key_path,
            subject=subject,
            from_email=self.config.email,
            to_email=self.config.recipient
        )
        
        print(f"  - S/MIME message: {smime_message_path}")
        return smime_message_path
    
    def send_message(self, smime_message_path: Path, dry_run: bool = False) -> bool:
        """Send the S/MIME message via SMTP.
        
        Args:
            smime_message_path: Path to S/MIME message.
            dry_run: If True, don't actually send the message.
            
        Returns:
            True if message was sent successfully.
        """
        with open(smime_message_path, "rb") as f:
            smime_content = f.read()
        
        print(">>>> S/MIME message preview:")
        print(smime_content.decode()[:500])
        print("...")
        
        if dry_run:
            print(f"\n[DRY RUN] Would send email to {self.config.recipient} via SMTP")
            return False
        
        ready = input(
            f"\nAre you sure you want to send email to {self.config.recipient} "
            f"via SMTP? (type 'yes' to confirm): "
        )
        
        if "yes" in ready.lower():
            print(">>>> Sending message via SMTP...")
            try:
                smtp_utils.send_smime_message(self.config, smime_message_path, dry_run=False)
                print("  - Message sent successfully!")
                return True
            except Exception as e:
                print(f"  - Error sending message: {e}")
                return False
        else:
            print("  - Message not sent (user cancelled)")
            return False
    
    def create_certificate_request(
        self,
        signer_cert_path: Optional[Path] = None,
        signer_key_path: Optional[Path] = None,
        send: bool = False
    ) -> Path:
        """Create and optionally send a certificate request.
        
        Args:
            signer_cert_path: Path to existing certificate for signing (optional).
            signer_key_path: Path to existing private key for signing (optional).
            send: Whether to send the message via email.
            
        Returns:
            Path to the created S/MIME message (if signing) or request file.
        """
        # Generate key and request
        request_path = self.generate_key_and_request()
        
        # If no signer provided, we're done (first-time creation)
        if not signer_cert_path or not signer_key_path:
            print("\n>>>> Certificate request created successfully!")
            print(f"  Request file: {request_path}")
            print(f"  Target directory: {self.target_dir}")
            print("\nNote: No existing certificate provided for signing.")
            print("Please send the request file manually for first-time certificate.")
            return request_path
        
        # Create MIME message
        mime_message_path = self.create_mime_message(request_path)
        
        # Sign with existing certificate
        smime_message_path = self.sign_and_create_smime(
            mime_message_path,
            signer_cert_path,
            signer_key_path
        )
        
        # Optionally send
        if send:
            self.send_message(smime_message_path)
        else:
            print(f"\n>>>> Certificate request created successfully!")
            print(f"  S/MIME message: {smime_message_path}")
            print(f"  Target directory: {self.target_dir}")
            print("\nTo send the message, run with --send flag or send manually:")
            print(f"  msmtp {self.config.recipient} < {smime_message_path}")
        
        return smime_message_path

