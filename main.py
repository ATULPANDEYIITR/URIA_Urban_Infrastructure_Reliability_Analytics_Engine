"""Repository entry point for the URIA command-line application."""

import runpy


if __name__ == "__main__":
    runpy.run_module("src.uria.cli", run_name="__main__")
