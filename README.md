# PostSignum Certificate Renewal Tool

A command-line tool for managing PostSignum certificate renewal via email. This tool automates the process of creating certificate signing requests (CSRs), signing them with existing certificates, and merging private keys with public certificates.

## Features

- ⚙️ **YAML Configuration**: Easy-to-edit configuration files for managing multiple certificates
- 🐍 **Pure Python**: No system dependencies required - uses native Python cryptography
- 🔐 **Automated CSR Generation**: Creates new private keys and certificate signing requests
- 📧 **Email Integration**: Signs and sends certificate requests via email using SMTP
- 🔄 **Certificate Merging**: Combines private keys and public certificates into PKCS#12 format
- 📁 **Year-based Organization**: Manages certificates in year-based directory structure
- 🔍 **Smart Detection**: Automatically finds and validates certificate files
- ✨ **Self-contained**: No need for openssl or msmtp system packages

## System Requirements

### Python Requirements

- Python 3.8 or higher
- click >= 8.0.0
- PyYAML >= 6.0
- cryptography >= 41.0.0

**No system dependencies required!** The tool uses native Python libraries for all cryptographic operations and email sending.

## Installation

### Install the Package

```bash
cd /path/to/tooling
pip install -e .    # Development mode (recommended)
# or
pip install .       # Normal installation
```

**That's it!** All dependencies (including cryptography for certificate operations) are automatically installed.

### Verify Installation

```bash
postsignum-cert-renewal --version
postsignum-cert-renewal --help
```

## Configuration

The tool uses a YAML configuration file to store your personal certificate information.

### Creating Your Configuration File

1. **Copy the example configuration:**

```bash
cp config.yaml.example config.yaml
# or create a custom named config
cp config.yaml.example my-config.yaml
```

2. **Edit with your information:**

```yaml
# PostSignum Certificate Renewal Configuration

# Personal Information
serial_number: "YOUR_SERIAL_NUMBER"
name: "Your Name"
title: "Ing."  # Optional title/prefix
email: "your@email.com"
phone: "123456789"
ic: "12345678"  # Your IČ (company/personal identification number)
revocation_pass: "YourRevocationPassword"

# Email Configuration
recipient: "podatelna.postsignum@cpost.cz"

# Certificate Parameters
cypher: "rsa:2048"  # or "rsa:4096" for stronger encryption

# File naming (optional - defaults are usually fine)
# filenames:
#   request: "request.req"
#   private_key: "privatekey.key"
#   public_cert: "certifikat.pem"
#   joined: "certifikat.p12"
```

### Using the Configuration

**Option 1: Place config.yaml in your working directory** (automatic detection)

```bash
# The tool will automatically find and use config.yaml
postsignum-cert-renewal create
```

**Option 2: Specify config file explicitly**

```bash
# Use a specific config file
postsignum-cert-renewal --config /path/to/my-config.yaml create
```

**Option 3: Use different configs for different certificates**

```bash
# Personal certificate
postsignum-cert-renewal --config config-personal.yaml create

# Business certificate
postsignum-cert-renewal --config config-business.yaml create
```

### Configuration Fields Explained

| Field | Required | Description | Example |
|-------|----------|-------------|---------|
| `serial_number` | Yes | Your certificate serial number from PostSignum | `"12345678"` |
| `name` | Yes | Your full name (first and last) | `"John Doe"` |
| `title` | No | Academic/professional title | `"Ing."`, `"Dr."` |
| `email` | Yes | Your email address | `"john.doe@example.com"` |
| `phone` | Yes | Your phone number | `"123456789"` |
| `ic` | Yes | IČ (Czech identification number) | `"12345678"` |
| `revocation_pass` | Yes | Password for revoking the certificate | `"SecurePass123"` |
| `recipient` | No | PostSignum email (default is correct) | `"podatelna.postsignum@cpost.cz"` |
| `cypher` | No | Encryption algorithm | `"rsa:2048"` or `"rsa:4096"` |
| `key_size` | No | RSA key size in bits | `2048` or `4096` |
| `smtp.host` | Yes | SMTP server hostname | `"smtp.gmail.com"` |
| `smtp.port` | Yes | SMTP server port | `587` (TLS) or `465` (SSL) |
| `smtp.use_tls` | Yes | Use TLS encryption | `true` or `false` |
| `smtp.username` | Yes | SMTP username | Your email address |
| `smtp.password` | Yes | SMTP password | Your email password or app password |

### SMTP Configuration (for email sending)

**No separate configuration file needed!** SMTP settings are in your `config.yaml`:

```yaml
smtp:
  host: "smtp.gmail.com"
  port: 587
  use_tls: true
  username: "your-email@gmail.com"
  password: "your-app-password"
```

**For Gmail:** Generate an [App Password](https://myaccount.google.com/apppasswords) instead of using your regular password.

**For other email providers:**
- **Outlook/Hotmail**: `smtp.office365.com`, port 587
- **Yahoo**: `smtp.mail.yahoo.com`, port 587
- **Custom SMTP**: Use your provider's SMTP settings

## Usage

The tool provides three main commands: `create`, `merge`, and `info`.

### Directory Structure

The tool works with a year-based directory structure:

```
.
├── 2024/
│   ├── privatekey.key
│   ├── certifikat.pem
│   └── certifikat.p12
├── 2025/
│   ├── request.req
│   ├── privatekey.key
│   ├── message.mime
│   └── message.smime
```

### Create Command

Create a new certificate request for renewal.

```bash
# Create certificate using config.yaml in current directory
postsignum-cert-renewal create

# Use a specific config file
postsignum-cert-renewal --config my-config.yaml create

# Create certificate with explicit directories
postsignum-cert-renewal create --old-dir ./2024 --new-dir ./2025

# Create and send immediately via email
postsignum-cert-renewal --config my-config.yaml create --send

# Create for specific year
postsignum-cert-renewal create --year 2026

# Use different base directory and config
postsignum-cert-renewal --base-dir /path/to/certs --config /path/to/config.yaml create
```

**What it does:**
1. Creates a new directory for the target year (if it doesn't exist)
2. Generates a new private key and certificate signing request (CSR)
3. Creates a MIME message with the CSR attached
4. Signs the message with your existing certificate (if available)
5. Optionally sends the signed message via msmtp

**Options:**
- `--old-dir PATH`: Directory with existing certificate for signing (default: current year)
- `--new-dir PATH`: Target directory for new certificate (default: next year)
- `--send`: Send the certificate request via email immediately
- `--year YEAR`: Target year for new certificate (default: next year)

### Merge Command

Merge private key and public certificate into PKCS#12 format.

```bash
# Merge certificates in current year directory
postsignum-cert-renewal merge

# Merge from specific directory
postsignum-cert-renewal merge --old-dir ./2025

# Merge with explicit file paths
postsignum-cert-renewal merge --private-key ./privatekey.key --public-cert ./QCA123.pem

# Specify output filename
postsignum-cert-renewal merge --output mycert.p12

# Merge for specific year
postsignum-cert-renewal merge --year 2025
```

**What it does:**
1. Finds or uses specified private key and public certificate
2. Validates that files are correct type
3. Copies files to standard locations
4. Creates a merged PKCS#12 (.p12) file

**Options:**
- `--old-dir PATH`: Directory with certificate files to merge
- `--new-dir PATH`: Target directory for merged certificate (default: same as old-dir)
- `--private-key PATH`: Explicit path to private key file
- `--public-cert PATH`: Explicit path to public certificate file
- `--output NAME`: Output filename for merged certificate (default: certifikat.p12)
- `--year YEAR`: Year directory to use (default: current year)

### Info Command

Display information about certificates in the directory structure.

```bash
# Show certificate status in current directory
postsignum-cert-renewal info

# Check specific directory
postsignum-cert-renewal info --directory /path/to/certs
```

**Output example:**
```
Certificate directory: /home/user/certs

  2024/
    ✓ Private key: privatekey.key
    ✓ Public certificate: certifikat.pem
    ✓ Merged certificate (PKCS#12): certifikat.p12

→ 2025/
    ✓ Certificate request: request.req
    ✓ Private key: privatekey.key
```

### Global Options

Available for all commands:

- `--config PATH`: Path to YAML configuration file (default: `config.yaml` in current directory)
- `--base-dir PATH`: Base directory for certificate management (default: current directory)
- `--version`: Show version information
- `--help`: Show help message

**Examples:**
```bash
# Use specific config file
postsignum-cert-renewal --config my-config.yaml create

# Use specific base directory
postsignum-cert-renewal --base-dir /path/to/certs info

# Combine options
postsignum-cert-renewal --config personal.yaml --base-dir ~/certs create
```

## Workflow Example

### First Time Setup

1. **Create your configuration file:**

```bash
# Copy the example config template
cp config.yaml.example config.yaml

# Edit with your information
nano config.yaml  # or your preferred editor
```

2. **Configure SMTP settings** in your config file:

Edit the `smtp` section in `my-config.yaml` with your email provider's settings.
All email configuration is now in the YAML file - no separate msmtp configuration needed!

### Initial Certificate Request (First Time)

If you don't have an existing certificate:

```bash
# Create first certificate request with your config
postsignum-cert-renewal --config my-config.yaml create
# This creates request.req and privatekey.key
# Send request.req manually to PostSignum
```

### Annual Certificate Renewal

When you have an existing certificate and need to renew:

```bash
# 1. Create new certificate request (uses current year to sign)
postsignum-cert-renewal --config my-config.yaml create --send

# 2. Wait for PostSignum to send you the new certificate via email
#    Save the certificate file (usually QCA*.pem) to the new year directory

# 3. Merge the new certificate with its private key
postsignum-cert-renewal merge --year 2025

# 4. Done! Your certificate is ready in certifikat.p12
```

### Quick Check

```bash
# See what certificates you have
postsignum-cert-renewal info
```

### Using Multiple Configurations

If you manage multiple certificates (personal, business, etc.):

```bash
# Create separate configs from the template
cp config.yaml.example personal-config.yaml
cp config.yaml.example business-config.yaml

# Edit each with different information
nano personal-config.yaml
nano business-config.yaml

# Use specific config for each certificate
postsignum-cert-renewal --config personal-config.yaml create
postsignum-cert-renewal --config business-config.yaml create
```

## File Types

The tool works with several file types:

- **`.req` / `.csr`**: Certificate Signing Request
- **`.key` / `*key.pem`**: Private key
- **`.pem` / `.crt` / `.cer`**: Public certificate
- **`.p12` / `.pfx`**: **PKCS#12 merged certificate (private + public in ONE file)** ✓
- **`.mime`**: MIME message (for email)
- **`.smime`**: S/MIME signed message (for email)

**Note:** The `.p12` file created by the `merge` command contains **both** your private key and public certificate in a single, password-protected file. This is the standard format for certificate distribution and is ready to import into browsers, email clients, and other applications.

### Verifying PKCS#12 File Contents

To verify your `.p12` file contains both parts:

```bash
# View certificate info
openssl pkcs12 -in certifikat.p12 -info -noout

# View the certificate (without private key)
openssl pkcs12 -in certifikat.p12 -clcerts -nokeys

# Verify private key is present
openssl pkcs12 -in certifikat.p12 -nocerts -noout
```

## Key Improvements

### Native Python Implementation

The tool now uses **pure Python libraries** for all operations:

- **Cryptography operations**: Uses `cryptography` library instead of `openssl` command
  - RSA key generation
  - Certificate signing requests (CSR)
  - PKCS#12 file creation
  - Certificate validation

- **Email sending**: Uses Python's `smtplib` instead of `msmtp`
  - Direct SMTP connection
  - TLS/SSL support
  - Configurable in YAML

**Benefits:**
- ✅ No system dependencies to install
- ✅ Cross-platform compatibility
- ✅ Easier deployment
- ✅ All configuration in one YAML file
- ✅ Better error messages
- ✅ Faster installation

## Troubleshooting

### Configuration File Issues

**Problem: "Configuration file not found"**

```bash
✗ Configuration file not found: config.yaml
```

**Solution:**
1. Create a configuration file: `cp config.yaml my-config.yaml`
2. Or specify the path: `postsignum-cert-renewal --config /path/to/config.yaml create`
3. Or place `config.yaml` in your working directory

**Problem: "Invalid YAML in configuration file"**

**Solution:**
- Check YAML syntax (indentation, colons, quotes)
- Validate with: `python -c "import yaml; yaml.safe_load(open('config.yaml'))"`
- Common issues:
  - Missing quotes around values with special characters
  - Incorrect indentation (use spaces, not tabs)
  - Missing colons after field names

**Problem: Default values being used instead of config**

**Solution:**
- Verify config file is being loaded: Tool prints "Using configuration: ..." at startup
- Check field names match exactly (case-sensitive)
- Ensure values are properly quoted in YAML

### SMTP Connection Issues

If email sending fails:

1. **Check SMTP settings** in your config.yaml
2. **Verify credentials**: Make sure username/password are correct
3. **Use app password**: For Gmail, Yahoo, create an app-specific password
4. **Check firewall**: Ensure outgoing SMTP port (587 or 465) is not blocked
5. **Test connection**: The tool will report SMTP errors clearly

Common errors:
- `Authentication failed`: Wrong username/password
- `Connection refused`: Wrong host/port or firewall blocking
- `TLS error`: Try setting `use_tls: false` for debugging

### Certificate Not Found

If the tool can't find your certificate:

1. Check the directory structure matches the year-based format
2. Use explicit paths with `--private-key` and `--public-cert`
3. Verify file names match expected patterns (see File Types section)

### Email Sending Issues

If `--send` fails:

1. Verify msmtp is configured correctly (`~/.msmtprc`)
2. Test msmtp separately: `echo "test" | msmtp recipient@example.com`
3. Check that your existing certificate is valid for signing
4. Verify email address in config file is correct

### Invalid Certificate Files

If you get "not a valid certificate" errors:

```bash
# Verify certificate manually
openssl x509 -in certifikat.pem -noout -text

# Verify private key manually
openssl rsa -in privatekey.key -noout -check
```

## Quick Reference

### Common Commands

```bash
# First time: Create config
cp config.yaml my-config.yaml
nano my-config.yaml

# Create certificate request
postsignum-cert-renewal --config my-config.yaml create

# Create and send via email
postsignum-cert-renewal --config my-config.yaml create --send

# Merge private key and public certificate
postsignum-cert-renewal merge --year 2025

# Check certificate status
postsignum-cert-renewal info

# Use different config for different certificates
postsignum-cert-renewal --config personal.yaml create
postsignum-cert-renewal --config business.yaml create
```

### Config File Template

```yaml
serial_number: "YOUR_SERIAL"
name: "Your Name"
title: "Ing."
email: "your@email.com"
phone: "777123456"
ic: "12345678"
revocation_pass: "YourPassword"
recipient: "podatelna.postsignum@cpost.cz"
cypher: "rsa:2048"
key_size: 2048

smtp:
  host: "smtp.gmail.com"
  port: 587
  use_tls: true
  username: "your@email.com"
  password: "your-app-password"
```

## License

MIT License - See LICENSE file

## Author

Jan Ščotka <ingscotka@gmail.com>

## Support

- **PostSignum certificates**: Contact podatelna.postsignum@cpost.cz
- **This tool**: Open an issue on the project repository
