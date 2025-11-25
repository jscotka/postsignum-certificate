"""Configuration module for certificate renewal."""

from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
import yaml


class CertificateConfig:
    """Configuration for certificate creation and management."""
    
    def __init__(self, base_dir: Optional[Path] = None, config_file: Optional[Path] = None):
        """Initialize configuration.
        
        Args:
            base_dir: Base directory for certificates. Defaults to current directory.
            config_file: Path to YAML configuration file. If None, uses defaults.
        """
        self.base_dir = base_dir or Path.cwd()
        self.current_year = datetime.now().year
        
        # Load configuration from YAML if provided
        config_data = {}
        if config_file:
            config_data = self._load_yaml_config(config_file)
        
        # User-specific configuration (from YAML or defaults)
        # NOTE: These are example values. Configure your actual data in config.yaml
        self.serial_number = config_data.get("serial_number", "12345678")
        self.name = config_data.get("name", "John Doe")
        title = config_data.get("title", "")
        self.full_name = f"{title} {self.name}".strip() if title else self.name
        self.email = config_data.get("email", "john.doe@example.com")
        self.phone = config_data.get("phone", "123456789")
        self.ic = config_data.get("ic", "12345678")
        self.revocation_pass = config_data.get("revocation_pass", "YourRevocationPassword")
        self.recipient = config_data.get("recipient", "podatelna.postsignum@cpost.cz")
        self.cypher = config_data.get("cypher", "rsa:2048")
        self.key_size = config_data.get("key_size", 2048)
        
        # SMTP configuration (from YAML or defaults)
        # NOTE: Configure your actual SMTP settings in config.yaml
        smtp_config = config_data.get("smtp", {})
        self.smtp_host = smtp_config.get("host", "smtp.example.com")
        self.smtp_port = smtp_config.get("port", 587)
        self.smtp_use_tls = smtp_config.get("use_tls", True)
        self.smtp_username = smtp_config.get("username", self.email)
        self.smtp_password = smtp_config.get("password", "")
        
        # File names (from YAML or defaults)
        filenames = config_data.get("filenames", {})
        self.request_filename = filenames.get("request", "request.req")
        self.private_key_filename = filenames.get("private_key", "privatekey.key")
        self.public_cert_filename = filenames.get("public_cert", "certifikat.pem")
        self.joined_filename = filenames.get("joined", "certifikat.p12")
        self.mime_message_filename = filenames.get("mime_message", "message.mime")
        self.smime_message_filename = filenames.get("smime_message", "message.smime")
    
    @staticmethod
    def _load_yaml_config(config_file: Path) -> Dict[str, Any]:
        """Load configuration from YAML file.
        
        Args:
            config_file: Path to YAML configuration file.
            
        Returns:
            Dictionary with configuration data.
            
        Raises:
            FileNotFoundError: If config file doesn't exist.
            yaml.YAMLError: If config file is invalid YAML.
        """
        config_file = Path(config_file)
        
        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_file}")
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f) or {}
            return config_data
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in configuration file: {e}")
    
    @staticmethod
    def find_config_file(search_dir: Optional[Path] = None) -> Optional[Path]:
        """Find config.yaml in the specified or current directory.
        
        Args:
            search_dir: Directory to search in. Defaults to current directory.
            
        Returns:
            Path to config.yaml if found, None otherwise.
        """
        search_dir = search_dir or Path.cwd()
        config_file = search_dir / "config.yaml"
        
        if config_file.exists():
            return config_file
        
        return None
    
    def get_year_dir(self, year: Optional[int] = None) -> Path:
        """Get directory path for a specific year.
        
        Args:
            year: Year for the directory. Defaults to current year.
            
        Returns:
            Path to the year directory.
        """
        year = year or self.current_year
        return self.base_dir / str(year)
    
    def get_current_year_dir(self) -> Path:
        """Get current year directory path."""
        return self.get_year_dir(self.current_year)
    
    def get_next_year_dir(self) -> Path:
        """Get next year directory path."""
        return self.get_year_dir(self.current_year + 1)
    
    @property
    def ident(self) -> str:
        """Generate certificate identity string."""
        first_name = self.name.split(' ')[0]
        last_name = self.name.split(' ')[1]
        return (
            f"/C=CZ/O={self.full_name} [IČ {self.ic}]/OU=1/CN={self.full_name}/"
            f"SN={last_name}/GN={first_name}/serialNumber={self.serial_number}/"
            f"emailAddress={self.email}/"
        )
    
    @property
    def plain_message(self) -> str:
        """Generate plain text message for certificate request."""
        return f"""
Zadam o vydani nasledneho certifikatu pro tento certifikat:

Seriove cislo: {self.serial_number}

Vydan certifikacni autoritou: PostSignum QCA VCA.
Vydan podle certifikacni politiky: osobní technologické

Heslo pro zneplatneni nasledneho certifikatu: {self.revocation_pass} 

KONTAKT: {self.name} {self.email} {self.phone}
"""

