"""Command-line interface for PostSignum Certificate Renewal tool."""

import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import click

from .config import CertificateConfig
from .creator import CertificateCreator
from .merger import CertificateMerger
from .utils import check_system_dependencies, find_certificate_files


@click.group()
@click.version_option(version="1.0.0")
@click.option(
    '--base-dir',
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    default=None,
    help='Base directory for certificate management (defaults to current directory)'
)
@click.option(
    '--config',
    type=click.Path(exists=True, file_okay=True, dir_okay=False, path_type=Path),
    default=None,
    help='Path to YAML configuration file (defaults to config.yaml in current directory)'
)
@click.pass_context
def main(ctx, base_dir: Optional[Path], config: Optional[Path]):
    """PostSignum Certificate Renewal Tool.
    
    A tool to create and merge PostSignum certificates via email.
    Manages certificates in year-based directory structure.
    """
    # Check system dependencies
    missing_deps = check_system_dependencies()
    if missing_deps:
        click.echo(
            click.style(
                f"Warning: Missing system dependencies: {', '.join(missing_deps)}",
                fg='yellow'
            ),
            err=True
        )
        click.echo(
            "Please install them using your package manager:",
            err=True
        )
        click.echo(f"  Fedora/RHEL: sudo dnf install {' '.join(missing_deps)}", err=True)
        click.echo(f"  Debian/Ubuntu: sudo apt install {' '.join(missing_deps)}", err=True)
        click.echo(f"  Arch: sudo pacman -S {' '.join(missing_deps)}", err=True)
        click.echo()
    
    # Initialize configuration
    base_dir = base_dir or Path.cwd()
    
    # Find or use config file
    config_file = config
    if not config_file:
        # Try to find config.yaml in current directory
        found_config = CertificateConfig.find_config_file(base_dir)
        if found_config:
            config_file = found_config
            click.echo(f"Using configuration: {config_file}")
    
    ctx.ensure_object(dict)
    
    try:
        ctx.obj['config'] = CertificateConfig(base_dir, config_file)
        ctx.obj['base_dir'] = base_dir
        ctx.obj['config_file'] = config_file
    except FileNotFoundError as e:
        click.echo(click.style(f"✗ {e}", fg='red'), err=True)
        sys.exit(1)
    except ValueError as e:
        click.echo(click.style(f"✗ {e}", fg='red'), err=True)
        sys.exit(1)


@main.command()
@click.option(
    '--old-dir',
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    default=None,
    help='Directory with existing certificate for signing (defaults to current year)'
)
@click.option(
    '--new-dir',
    type=click.Path(file_okay=False, dir_okay=True, path_type=Path),
    default=None,
    help='Target directory for new certificate request (defaults to next year)'
)
@click.option(
    '--send',
    is_flag=True,
    default=False,
    help='Send the certificate request via email after creation'
)
@click.option(
    '--year',
    type=int,
    default=None,
    help='Target year for new certificate (defaults to next year)'
)
@click.pass_context
def create(ctx, old_dir: Optional[Path], new_dir: Optional[Path], send: bool, year: Optional[int]):
    """Create a new certificate request.
    
    Generates a new private key and certificate signing request (CSR).
    If an existing certificate is available, signs the request with it.
    
    Examples:
    
      # Create certificate for next year using current year's cert
      $ postsignum-cert-renewal create
      
      # Create certificate with explicit directories
      $ postsignum-cert-renewal create --old-dir ./2024 --new-dir ./2025
      
      # Create and immediately send via email
      $ postsignum-cert-renewal create --send
    """
    config: CertificateConfig = ctx.obj['config']
    base_dir: Path = ctx.obj['base_dir']
    
    current_year = datetime.now().year
    target_year = year or (current_year + 1)
    
    # Determine directories
    if not old_dir:
        # Use current year directory
        old_dir = base_dir / str(current_year)
        if not old_dir.exists():
            click.echo(
                click.style(
                    f"Warning: Current year directory not found: {old_dir}",
                    fg='yellow'
                )
            )
            click.echo("Creating first certificate request without existing certificate...")
            old_dir = None
    
    if not new_dir:
        # Use next year directory
        new_dir = base_dir / str(target_year)
    
    # Create target directory
    new_dir.mkdir(parents=True, exist_ok=True)
    
    click.echo(f"Creating certificate request for year {target_year}")
    click.echo(f"Target directory: {new_dir}")
    
    # Find existing certificate for signing (if available)
    signer_cert_path = None
    signer_key_path = None
    
    if old_dir and old_dir.exists():
        click.echo(f"Looking for existing certificate in: {old_dir}")
        _, key, cert = find_certificate_files(old_dir)
        
        if key and cert:
            signer_key_path = key
            signer_cert_path = cert
            click.echo(f"  Found private key: {key.name}")
            click.echo(f"  Found certificate: {cert.name}")
        else:
            click.echo(
                click.style(
                    "  No valid certificate found for signing",
                    fg='yellow'
                )
            )
    
    # Create certificate request
    creator = CertificateCreator(config, new_dir)
    
    try:
        result_path = creator.create_certificate_request(
            signer_cert_path=signer_cert_path,
            signer_key_path=signer_key_path,
            send=send
        )
        
        click.echo()
        click.echo(click.style("✓ Certificate request created successfully!", fg='green'))
        click.echo(f"  Output: {result_path}")
        
    except subprocess.CalledProcessError as e:
        click.echo(
            click.style(f"✗ Error creating certificate: {e}", fg='red'),
            err=True
        )
        sys.exit(1)
    except Exception as e:
        click.echo(
            click.style(f"✗ Unexpected error: {e}", fg='red'),
            err=True
        )
        sys.exit(1)


@main.command()
@click.option(
    '--old-dir',
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    default=None,
    help='Directory with certificate files to merge'
)
@click.option(
    '--new-dir',
    type=click.Path(file_okay=False, dir_okay=True, path_type=Path),
    default=None,
    help='Target directory for merged certificate (defaults to old-dir)'
)
@click.option(
    '--private-key',
    type=click.Path(exists=True, file_okay=True, dir_okay=False, path_type=Path),
    default=None,
    help='Explicit path to private key file'
)
@click.option(
    '--public-cert',
    type=click.Path(exists=True, file_okay=True, dir_okay=False, path_type=Path),
    default=None,
    help='Explicit path to public certificate file'
)
@click.option(
    '--output',
    type=str,
    default=None,
    help='Output filename for merged certificate (default: certifikat.p12)'
)
@click.option(
    '--year',
    type=int,
    default=None,
    help='Year directory to use (defaults to current year)'
)
@click.pass_context
def merge(
    ctx,
    old_dir: Optional[Path],
    new_dir: Optional[Path],
    private_key: Optional[Path],
    public_cert: Optional[Path],
    output: Optional[str],
    year: Optional[int]
):
    """Merge private key and public certificate into PKCS#12 format.
    
    Automatically detects certificate files in the specified directory
    or uses explicitly provided file paths.
    
    Examples:
    
      # Merge certificates in current year directory
      $ postsignum-cert-renewal merge
      
      # Merge certificates from specific directory
      $ postsignum-cert-renewal merge --old-dir ./2025
      
      # Merge with explicit file paths
      $ postsignum-cert-renewal merge --private-key key.pem --public-cert cert.pem
    """
    config: CertificateConfig = ctx.obj['config']
    base_dir: Path = ctx.obj['base_dir']
    
    # Determine source directory
    if not old_dir:
        if year:
            old_dir = base_dir / str(year)
        else:
            # Try current year, then next year
            current_year = datetime.now().year
            old_dir = base_dir / str(current_year)
            
            if not old_dir.exists():
                next_year_dir = base_dir / str(current_year + 1)
                if next_year_dir.exists():
                    old_dir = next_year_dir
                else:
                    # Use current directory as fallback
                    old_dir = base_dir
    
    if not old_dir.exists():
        click.echo(
            click.style(f"✗ Directory not found: {old_dir}", fg='red'),
            err=True
        )
        sys.exit(1)
    
    click.echo(f"Merging certificates from: {old_dir}")
    
    # Create merger
    merger = CertificateMerger(config, old_dir, new_dir)
    
    try:
        p12_path = merger.merge_certificates(
            private_key_path=private_key,
            public_cert_path=public_cert,
            output_name=output
        )
        
        click.echo()
        click.echo(click.style("✓ Certificates merged successfully!", fg='green'))
        click.echo(f"  PKCS#12 file: {p12_path}")
        click.echo(f"  Contains: Private key + Public certificate (combined)")
        click.echo()
        click.echo("This single .p12 file contains both the private and public parts.")
        click.echo("You can now import this certificate into your applications.")
        
    except FileNotFoundError as e:
        click.echo(
            click.style(f"✗ File not found: {e}", fg='red'),
            err=True
        )
        sys.exit(1)
    except ValueError as e:
        click.echo(
            click.style(f"✗ Invalid certificate file: {e}", fg='red'),
            err=True
        )
        sys.exit(1)
    except Exception as e:
        click.echo(
            click.style(f"✗ Unexpected error: {e}", fg='red'),
            err=True
        )
        sys.exit(1)


@main.command()
@click.option(
    '--directory',
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    default=None,
    help='Directory to check for certificates'
)
@click.pass_context
def info(ctx, directory: Optional[Path]):
    """Display information about certificates in the directory structure.
    
    Shows the year-based directory structure and certificate status.
    """
    config: CertificateConfig = ctx.obj['config']
    base_dir: Path = ctx.obj['base_dir']
    
    check_dir = directory or base_dir
    
    click.echo(f"Certificate directory: {check_dir}")
    click.echo()
    
    # Find year directories
    current_year = datetime.now().year
    year_dirs = sorted([d for d in check_dir.iterdir() if d.is_dir() and d.name.isdigit()])
    
    if not year_dirs:
        click.echo("No year directories found.")
        click.echo()
        click.echo("To create a new certificate request:")
        click.echo("  postsignum-cert-renewal create")
        return
    
    for year_dir in year_dirs:
        year = int(year_dir.name)
        is_current = year == current_year
        
        marker = "→" if is_current else " "
        click.echo(f"{marker} {year}/")
        
        # Find certificates
        req, key, cert = find_certificate_files(year_dir)
        
        if req:
            click.echo(f"    ✓ Certificate request: {req.name}")
        if key:
            click.echo(f"    ✓ Private key: {key.name}")
        if cert:
            click.echo(f"    ✓ Public certificate: {cert.name}")
        
        # Check for merged certificate
        p12_file = year_dir / config.joined_filename
        if p12_file.exists():
            click.echo(f"    ✓ Merged certificate (PKCS#12): {p12_file.name}")
        
        if not any([req, key, cert]):
            click.echo("    (empty directory)")
        
        click.echo()


if __name__ == '__main__':
    main()

