from pathlib import Path

from setuptools import setup, find_packages

from lc_export._version import __version__

setup(
    name="lc-export",
    version=__version__,
    url="https://github.com/shreshthdhimole/lc-export",
    license="MIT",
    author="Shreshth",
    description="Python script to export your LeetCode solutions",
    long_description=Path(__file__).with_name("README.md").read_text(encoding="utf-8"),
    long_description_content_type="text/markdown",
    keywords=["leetcode", "leetcode-solutions", "lc-export"],
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.14",
        "Operating System :: OS Independent",
    ],
    packages=find_packages(),
    install_requires=["dataclasses_json", "requests"],
    extras_require={"browser": ["playwright>=1.56"]},
    python_requires=">=3.14",
    entry_points={
        "console_scripts": [
            "lc-export=lc_export.__main__:main",
        ]
    },
)
