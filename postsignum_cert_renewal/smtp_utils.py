"""SMTP utilities for sending emails using native Python."""

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email.header import Header
from email import encoders
from email import message_from_bytes
from pathlib import Path
from typing import Optional

from .config import CertificateConfig


def send_email_with_attachment(
    config: CertificateConfig,
    subject: str,
    body: str,
    attachment_path: Path,
    dry_run: bool = False
) -> bool:
    """Send email with attachment using SMTP.
    
    Args:
        config: Certificate configuration with SMTP settings.
        subject: Email subject.
        body: Email body text.
        attachment_path: Path to file to attach.
        dry_run: If True, don't actually send the email.
        
    Returns:
        True if email was sent successfully.
        
    Raises:
        smtplib.SMTPException: If email sending fails.
    """
    # Create message
    msg = MIMEMultipart()
    msg['From'] = config.email
    msg['To'] = config.recipient
    msg['Subject'] = subject
    
    # Add body
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    # Add attachment
    filename = attachment_path.name
    with open(attachment_path, 'rb') as f:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(f.read())
    
    encoders.encode_base64(part)
    part.add_header(
        'Content-Disposition',
        f'attachment; filename={filename}'
    )
    msg.attach(part)
    
    if dry_run:
        print(f"[DRY RUN] Would send email to {config.recipient}")
        print(f"Subject: {subject}")
        print(f"Attachment: {filename}")
        return False
    
    # Send email
    try:
        if config.smtp_use_tls:
            # Use TLS
            with smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=30) as server:
                server.starttls()
                if config.smtp_password:
                    server.login(config.smtp_username, config.smtp_password)
                server.send_message(msg)
        else:
            # No TLS
            with smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=30) as server:
                if config.smtp_password:
                    server.login(config.smtp_username, config.smtp_password)
                server.send_message(msg)
        
        return True
    
    except smtplib.SMTPException as e:
        raise smtplib.SMTPException(f"Failed to send email: {e}")


def send_smime_message(
    config: CertificateConfig,
    smime_message_path: Path,
    dry_run: bool = False
) -> bool:
    """Send S/MIME signed message via SMTP.
    
    Args:
        config: Certificate configuration with SMTP settings.
        smime_message_path: Path to S/MIME message file.
        dry_run: If True, don't actually send the email.
        
    Returns:
        True if email was sent successfully.
        
    Raises:
        smtplib.SMTPException: If email sending fails.
    """
    # Read S/MIME message as bytes (to preserve encoding)
    with open(smime_message_path, 'rb') as f:
        smime_bytes = f.read()
    
    if dry_run:
        print(f"[DRY RUN] Would send S/MIME email to {config.recipient}")
        print(f"From: {config.email}")
        return False
    
    # Parse the message to handle encoding properly
    try:
        # Try to parse as email message
        msg = message_from_bytes(smime_bytes)
    except Exception:
        # If parsing fails, send raw content
        smime_content = smime_bytes.decode('utf-8', errors='replace')
        msg = None
    
    # Send email
    try:
        if config.smtp_use_tls:
            # Use TLS
            with smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=30) as server:
                server.starttls()
                if config.smtp_password:
                    server.login(config.smtp_username, config.smtp_password)
                
                if msg:
                    # Send parsed message
                    server.send_message(msg, from_addr=config.email, to_addrs=config.recipient)
                else:
                    # Send raw content
                    server.sendmail(config.email, config.recipient, smime_content)
        else:
            # No TLS
            with smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=30) as server:
                if config.smtp_password:
                    server.login(config.smtp_username, config.smtp_password)
                
                if msg:
                    # Send parsed message
                    server.send_message(msg, from_addr=config.email, to_addrs=config.recipient)
                else:
                    # Send raw content
                    server.sendmail(config.email, config.recipient, smime_content)
        
        return True
    
    except smtplib.SMTPException as e:
        raise smtplib.SMTPException(f"Failed to send S/MIME email: {e}")


def test_smtp_connection(config: CertificateConfig) -> bool:
    """Test SMTP connection and authentication.
    
    Args:
        config: Certificate configuration with SMTP settings.
        
    Returns:
        True if connection successful.
    """
    try:
        if config.smtp_use_tls:
            with smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=10) as server:
                server.starttls()
                if config.smtp_password:
                    server.login(config.smtp_username, config.smtp_password)
        else:
            with smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=10) as server:
                if config.smtp_password:
                    server.login(config.smtp_username, config.smtp_password)
        
        return True
    
    except smtplib.SMTPException:
        return False
    except Exception:
        return False

