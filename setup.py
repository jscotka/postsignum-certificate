#!/usr/bin/env python3
"""Setup script for postsignum_cert_renewal package."""

from setuptools import setup, find_packages
from pathlib import Path

# Read the contents of README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding='utf-8')

setup(
    name="postsignum-cert-renewal",
    version="1.0.0",
    author="Jan Ščotka",
    author_email="ingscotka@gmail.com",
    description="Tool to create and merge PostSignum certificates via email",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/postsignum-cert-renewal",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Security :: Cryptography",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=[
        "click>=8.0.0",
        "PyYAML>=6.0",
        "cryptography>=41.0.0",
    ],
    entry_points={
        "console_scripts": [
            "postsignum-cert-renewal=postsignum_cert_renewal.cli:main",
        ],
    },
    include_package_data=True,
)

