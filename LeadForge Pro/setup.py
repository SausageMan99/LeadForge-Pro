from setuptools import setup, find_packages

setup(
    name="leadforge",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "requests==2.32.3",
        "beautifulsoup4==4.12.3",
        "lxml==5.3.0",
        "cloudscraper==1.2.71",
        "googlemaps==4.10.0",
        "googlesearch-python==1.3.0",
        "anthropic==0.40.0",
        "openpyxl==3.1.5",
        "pandas==2.2.3",
        "click==8.1.8",
        "rich==13.9.4",
        "python-dotenv==1.0.1",
    ],
    entry_points={
        "console_scripts": [
            "leadforge=leadforge.cli:main",
        ],
    },
    python_requires=">=3.9",
)
